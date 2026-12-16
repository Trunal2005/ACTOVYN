"""Read a bounded numerical registry and make local diagnostic predictions."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from math import exp, sqrt
from pathlib import Path
from time import perf_counter_ns
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, ValidationError, model_validator

from .inference import local_write
from .intent_features import CLASSES, characters, words

REGISTRY = Path(__file__).resolve().parents[2]/'ml'/'registry'
ANALYZERS = {'word':words,'char':characters}
VERSION = '1.0.0'
MAX_MODEL_SIZE = 8_000_000
router = APIRouter(prefix='/api/v1/intent-model',tags=['Local intent model'])
Release = Literal['v1','v2']


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid',strict=True)


class ModelData(Strict):
    schema_version: Literal[1] = Field(alias='schema',serialization_alias='schema')
    classes: list[str]
    intercept: list[FiniteFloat]
    temperature: FiniteFloat = Field(gt=0,le=10)
    threshold: FiniteFloat = Field(ge=.825,le=1)
    margin: FiniteFloat = Field(ge=.25,le=1)
    features: dict[Literal['word','char'],dict[str,list[FiniteFloat]]]

    @model_validator(mode='after')
    def shape(self):
        width=len(CLASSES)
        if tuple(self.classes)!=CLASSES or len(self.intercept)!=width or not self.features:
            raise ValueError('Invalid class layout')
        for vocab in self.features.values():
            if not vocab or any(not name or len(name)>160 or len(vector)!=width+1 or vector[0]<=0
                                for name,vector in vocab.items()):
                raise ValueError('Invalid feature vector')
        return self


class Manifest(Strict):
    schema_version: Literal[1] = Field(alias='schema',serialization_alias='schema')
    version: Literal['1.0.0','2.0.0']
    candidate: Literal['nb-word','lr-word','lr-char','lr-combined','svm-combined']
    artifact: Literal['intent-v1.json','intent-v2.json']
    size_bytes: int = Field(gt=0,lt=MAX_MODEL_SIZE)
    sha256: str = Field(pattern='^[0-9a-f]{64}$')
    dataset_sha256: str = Field(pattern='^[0-9a-f]{64}$')
    dataset_rows: int = Field(gt=0,le=10000)
    training_library: str
    calibration: Literal['temperature scaling']
    approval_authority: Literal[False]
    activation: Literal['shadow-only']
    serialize_ms: FiniteFloat


class Prediction(Strict):
    version: str
    intent: str
    confidence: float
    margin: float
    matched_features: int
    threshold: float
    abstained: bool
    latency_ms: float
    scores: dict[str,float]


class Input(Strict):
    instruction: str = Field(min_length=3,max_length=800)


class Readiness(Strict):
    ready: bool
    default_route: Literal['hybrid'] = 'hybrid'
    manifest: Manifest | None = None


def bounded_file(path, limit):
    if path.is_symlink():
        raise ValueError('Symlinked registry data')
    with path.open('rb') as stream:
        data=stream.read(limit+1)
    if not 0<len(data)<=limit:
        raise ValueError('Registry file exceeds its limit')
    return data


def load(directory, release: Release = 'v1'):
    if release not in ('v1','v2'):
        raise ValueError('Unknown intent-model release')
    evaluation=json.loads(bounded_file(directory/f'evaluation-{release}.json',64_000))
    manifest=Manifest.model_validate(evaluation['manifest'])
    if manifest.artifact!=f'intent-{release}.json' or manifest.version!=f'{release[1]}.0.0':
        raise ValueError('Registry release identity mismatch')
    blob=bounded_file(directory/manifest.artifact,4_000_000 if release=='v1' else MAX_MODEL_SIZE)
    if len(blob)!=manifest.size_bytes or sha256(blob).hexdigest()!=manifest.sha256:
        raise ValueError('Model digest mismatch')
    return manifest,ModelData.model_validate_json(blob),evaluation


@lru_cache(maxsize=2)
def registered(release: Release = 'v1'):
    try:
        return load(REGISTRY,release)
    except (OSError,ValueError,TypeError,KeyError,ValidationError):
        return None


def infer(model,text,version=VERSION):
    start=perf_counter_ns()
    logits=list(model.intercept)
    matched=0
    for kind,vocab in model.features.items():
        counts=Counter(ANALYZERS[kind](text))
        items=[(count*vocab[token][0],vocab[token][1:]) for token,count in counts.items() if token in vocab]
        norm=sqrt(sum(weight*weight for weight,_ in items))
        matched+=len(items)
        for weight,coefs in items:
            for index,coef in enumerate(coefs):
                logits[index]+=weight/norm*coef
    top=max(logits)
    weights=[exp((logit-top)/model.temperature) for logit in logits]
    denominator=sum(weights)
    probabilities=dict(zip(CLASSES,(weight/denominator for weight in weights)))
    best,runner_up=sorted(probabilities,key=probabilities.__getitem__,reverse=True)[:2]
    margin=probabilities[best]-probabilities[runner_up]
    confidence=probabilities[best]
    return Prediction(version=version,intent=best,confidence=confidence,margin=margin,threshold=model.threshold,
                      matched_features=matched,abstained=not matched or confidence<model.threshold or margin<model.margin,
                      latency_ms=(perf_counter_ns()-start)/1_000_000,scores=probabilities)


def predict(instruction,release: Release = 'v1'):
    entry=registered(release)
    return infer(entry[1],instruction,entry[0].version) if entry else None


def diagnostic_write(request: Request):
    local_write(request)
    if request.headers.get('x-actovyn-ml')!='1':
        raise HTTPException(403,'Use the local model tester request header.')


@router.get('/status',response_model=Readiness)
def status(release: Release = 'v1'):
    entry=registered(release)
    return Readiness(ready=entry is not None,manifest=entry[0] if entry else None)


@router.get('/evaluation')
def evaluation(release: Release = 'v1'):
    entry=registered(release)
    if entry is None:
        raise HTTPException(503,'The trained local registry is unavailable.')
    return entry[2]


@router.post('/predict',dependencies=[Depends(diagnostic_write)],response_model=Prediction)
def diagnostics(payload:Input,release: Release = 'v1'):
    result=predict(payload.instruction,release)
    if result is None:
        raise HTTPException(503,'The trained local registry is unavailable.')
    return result
