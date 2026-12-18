"""Experimental evidence classification with bounded numerical artifacts."""
import hashlib
import json
import math
import re
from pathlib import Path
from functools import lru_cache

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .evidence_policy import keywords, supports, INSTRUCTION_TEXT, MISSING
from .neural_policy import bounded

ROOT = Path(__file__).resolve().parents[2] / 'ml/part20'
LABELS = ('contradicted', 'insufficient', 'supported')
FEATURES = ('question overlap', 'answer overlap', 'answer exact', 'answer numeric', 'numeric match',
            'other numeric', 'sentence overlap', 'adjacent overlap', 'negative near answer', 'uncertainty',
            'limit request', 'limit near answer', 'hypothetical near answer', 'historical near answer', 'answer length')
NUM = re.compile(r'\b\d+(?:\.\d+)?\b')
NEG = re.compile(r'\b(?:not|never|no|rejected|incorrect|prohibited|cannot)\b', re.I)
LIMIT = re.compile(r'\b(?:maximum|minimum|limit|allowed|permitted|shall|must not)\b', re.I)
HYP = re.compile(r'\b(?:rehearsal|hypothetical|example|simulation|practice|proposed)\b', re.I)
HIST = re.compile(r'\b(?:previously|formerly|obsolete|historical|old|superseded)\b', re.I)
SENTENCES = re.compile(r'\n+|(?<=[.!?])\s+')


def vector(question, answer, passage):
    q, a, p = keywords(question), keywords(answer), keywords(passage)
    coverage = lambda target, content: len(target & content) / max(1, len(target))
    exact = lambda text: bool(re.search(r'(?<!\w)' + re.escape(answer.strip()) + r'(?!\w)', text, re.I))
    sentences = SENTENCES.split(passage)
    relevant = [i for i, line in enumerate(sentences) if exact(line)]
    near = [sentences[i] for i in relevant]
    windows = [' '.join(sentences[max(0,i-1):i+1]) for i in relevant]
    numbers, observed = set(NUM.findall(answer)), set(NUM.findall(passage))
    return [coverage(q,p), coverage(a,p), float(exact(passage)), float(bool(numbers)),
            coverage(numbers,observed), float(bool(observed-numbers)),
            max((coverage(q,keywords(s)) for s in near), default=0),
            max((coverage(q,keywords(s)) for s in windows), default=0),
            float(any(NEG.search(s) for s in near)), float(bool(MISSING.search(passage))),
            float(bool(LIMIT.search(question))), float(any(LIMIT.search(s) for s in near)),
            float(any(HYP.search(s) for s in near)), float(any(HIST.search(s) for s in near)), min(len(answer)/100,1)]


def deterministic(question, answer, passage):
    x = vector(question, answer, passage)
    if INSTRUCTION_TEXT.search(passage) or not x[2] or x[9]:
        return 'insufficient'
    if x[8] and x[6] >= .3:
        return 'contradicted'
    if x[12] or x[13] or (x[10] and not x[11]):
        return 'insufficient'
    return 'supported' if supports(question, passage, strict=True) and x[7] >= .3 else 'insufficient'


def load_model(directory=ROOT):
    raw = bounded(directory / 'weights.json', 100_000)
    manifest = json.loads(bounded(directory / 'manifest.json', 100_000))
    if hashlib.sha256(raw).hexdigest() != manifest['weightsSha256']:
        raise ValueError('AVE digest mismatch')
    model = json.loads(raw)
    if model['features'] != list(FEATURES) or model['classes'] != list(LABELS):
        raise ValueError('AVE schema mismatch')
    sizes = [len(FEATURES), *model['hidden'], len(LABELS)]
    if model['hidden'] not in ([], [16]) or len(model['layers']) != len(sizes)-1:
        raise ValueError('AVE architecture mismatch')
    for layer, n, m in zip(model['layers'], sizes[:-1], sizes[1:], strict=True):
        if len(layer['weights']) != n or len(layer['bias']) != m or any(len(row)!=m for row in layer['weights']):
            raise ValueError('AVE tensor shape mismatch')
        if any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1000 for row in [*layer['weights'],layer['bias']] for x in row):
            raise ValueError('AVE tensor value invalid')
    return model, manifest


def probabilities(model, features):
    for i, layer in enumerate(model['layers']):
        features = [b+sum(w*x for w,x in zip(column,features,strict=True)) for column,b in zip(zip(*layer['weights'],strict=True),layer['bias'],strict=True)]
        if i < len(model['layers'])-1:
            features = [math.tanh(x) for x in features]
    weights = [math.exp(x-max(features)) for x in features]
    return [x/sum(weights) for x in weights]


@lru_cache(maxsize=1)
def registered():
    return load_model()


router = APIRouter(prefix='/api/v1/ave', tags=['Training Lab'])


class Claim(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    question: str = Field(min_length=3,max_length=500)
    answer: str = Field(min_length=1,max_length=200)
    passage: str = Field(min_length=1,max_length=4000)


class Prediction(BaseModel):
    prediction: str
    scores: dict[str,float]
    deterministic: str
    activation: str = 'research only'


class TrainingStatus(BaseModel):
    selected: str
    parameters: int
    updates: int
    seconds: float
    activation: str
    external_accuracy: float
    synthetic_accuracy: float
    closed_loop_correct: int
    closed_loop_cases: int
    calibration: list[dict[str,float | None]]
    external_confusion: list[list[int]]
    synthetic_confusion: list[list[int]]
    final_training_loss: float
    final_development_loss: float


@router.get('/status',response_model=TrainingStatus)
def status():
    try:
        _, manifest = registered()
        evaluation=json.loads(bounded(ROOT/'evaluation.json',100_000))
        loop=json.loads(bounded(ROOT/'closed-loop.json',300_000))['methods']['ave']
        return TrainingStatus(**manifest,external_accuracy=evaluation['squad'][manifest['selected']]['accuracy'],
                              synthetic_accuracy=evaluation['actovyn'][manifest['selected']]['accuracy'],
                              closed_loop_correct=loop['correct'],closed_loop_cases=loop['cases'],
                              external_confusion=evaluation['squad'][manifest['selected']]['confusion'],
                              synthetic_confusion=evaluation['actovyn'][manifest['selected']]['confusion'],
                              final_training_loss=manifest['loss'][-1]['train'],final_development_loss=manifest['loss'][-1]['dev'])
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise HTTPException(503,'AVE artifact unavailable') from exc


@router.post('/verify', response_model=Prediction)
def verify(claim: Claim):
    try:
        model,_ = registered()
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise HTTPException(503,'AVE artifact unavailable') from exc
    scores = dict(zip(LABELS,probabilities(model,vector(claim.question,claim.answer,claim.passage)),strict=True))
    return Prediction(prediction=max(scores,key=scores.get),scores=scores,
                      deterministic=deterministic(claim.question,claim.answer,claim.passage))
