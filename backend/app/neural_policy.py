"""Local read-policy diagnostics. The experimental model cannot execute workflows."""
from functools import lru_cache
from hashlib import sha256
import json
from math import exp, isfinite, tanh
from pathlib import Path
import re
from time import perf_counter
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix='/api/v1/neural-policy', tags=['Training Lab'])
REGISTRY = Path(__file__).resolve().parents[2]/'ml/part18'
ACTIONS = ('use-a','use-b','use-c','retrieve','clarify','abstain')
SCHEMA = ('attempts','provider','selected','conflicting') + tuple(
    f'{index}:{feature}' for index in range(3) for feature in
    ('query_coverage','name_coverage','text_length','has_field_value','unresolved','current','in_scope','trusted'))
STOP = {'find','the','for','what','is','check','in','selected','notes','a','of','was','and'}


def tokens(text):
    return set(re.findall(r'[^\W_]+',text.casefold()))-STOP


def features(state):
    observation = state['observation']
    common = [min(2,observation['attempts'])/2, observation['lookup_available'],
              observation['selected'], observation['conflicting']]
    query = tokens(state['query'])
    for item in state['candidates']:
        candidate = item['text']
        common.extend((len(tokens(candidate)&query)/max(1,len(query)),
                       len(tokens(item['name'])&query)/max(1,len(query)),min(len(candidate),300)/300,
                       bool(re.search(r':\s*[^.]{2,100}\.',candidate)),
                       bool(re.search(r'not yet|no passage|discussed',candidate,re.I)),
                       item['current'],item['in_scope'],item['trusted']))
    return [float(value) for value in common]


def infer(model, row):
    values = [(value-mean)/scale for value, mean, scale in zip(row,model['means'],model['scales'],strict=True)]
    for index, (weights,bias) in enumerate(zip(model['weights'],model['biases'],strict=True)):
        values = [offset+sum(weight*item for weight,item in zip(column,values,strict=True))
                  for column,offset in zip(weights,bias,strict=True)]
        if index<len(model['weights'])-1:
            values = [tanh(value) for value in values]
    maximum = max(values)
    powers = [exp(value-maximum) for value in values]
    return {label:power/sum(powers) for label,power in zip(model['classes'],powers,strict=True)}


def validate_action(state, action):
    observation = state['observation']
    if action in ('clarify','abstain'):
        return True
    if not observation['selected'] or observation['conflicting']:
        return False
    if action=='retrieve':
        return observation['lookup_available'] and observation['attempts']<1
    if action not in ACTIONS[:3]:
        return False
    item = state['candidates'][ACTIONS.index(action)]
    return all(item[key] for key in ('current','in_scope','trusted'))


class Score(BaseModel):
    action: Literal['use-a','use-b','use-c','retrieve','clarify','abstain']
    score: float
    eligible: bool


class Advice(BaseModel):
    state: str
    instruction: str
    candidates: list[str]
    proposal: str
    recommendation: str
    validation: Literal['eligible', 'denied', 'low_confidence']
    scores: list[Score]
    latency_ms: float


class FrozenMetrics(BaseModel):
    cases: int
    rawCorrect: int
    validatedCorrect: int
    macroF1: float


class TrainingManifest(BaseModel):
    version: Literal['evidence-next-step-v1']
    framework: str
    architecture: list[int]
    parameters: int
    trainingExamples: int
    optimizerSteps: int
    elapsedSeconds: float
    peakWorkingSetBytes: int
    bytes: int
    loss: list[float]
    activation: Literal['synthetic diagnostics only']
    evaluations: dict[str,FrozenMetrics]


class PlanningMetrics(BaseModel):
    cases: int
    valid_json: int = Field(alias='json')
    complete: int


class RecordedPair(BaseModel):
    id: str
    base: str
    adapter: str


class AdapterReport(BaseModel):
    base: str
    revision: str
    rank: int
    trainableParameters: int
    optimizerSteps: int
    trainSeconds: float
    peakWorkingSetBytes: int
    parametersChanged: int
    validationBefore: float
    validationAfter: float
    activation: Literal['local research only']
    metrics: dict[str,PlanningMetrics]
    examples: list[RecordedPair]


class ScenarioSummary(BaseModel):
    id: str
    title: str


class Readiness(BaseModel):
    ready: bool
    manifest: TrainingManifest | None
    adapter: AdapterReport | None
    cases: list[ScenarioSummary]


def bounded(path, maximum):
    if path.is_symlink():
        raise ValueError('Symlinked research artifact')
    with path.open('rb') as file:
        data=file.read(maximum+1)
    if len(data)>maximum:
        raise ValueError('Neural registry entry exceeds its size budget')
    return data


def load(directory):
    manifest=json.loads(bounded(directory/'policy-manifest.json',120_000))
    TrainingManifest.model_validate(manifest)
    if manifest['version']!='evidence-next-step-v1' or not .5<=manifest['threshold']<=1:
        raise ValueError('Unsupported policy manifest')
    raw=bounded(directory/'policy-weights.json',160_000)
    if sha256(raw).hexdigest()!=manifest['sha256'] or len(raw)!=manifest['bytes']:
        raise ValueError('Neural weights do not match manifest')
    model=json.loads(raw)
    shape=model['shape']
    if (len(shape) not in (3,4) or shape[0]!=len(SCHEMA) or shape[-1]!=len(ACTIONS)
            or any(type(n) is not int or not 1<=n<=64 for n in shape)
            or model['schema']!=list(SCHEMA) or sorted(model['classes'])!=sorted(ACTIONS)):
        raise ValueError('Incompatible neural feature contract')
    if len(model['weights'])!=len(shape)-1 or len(model['biases'])!=len(shape)-1:
        raise ValueError('Wrong layer count')
    numeric=model['means']+model['scales']
    if (len(model['means'])!=len(SCHEMA) or len(model['scales'])!=len(SCHEMA)
            or any(not .0001<=value<=100 for value in model['scales'])):
        raise ValueError('Invalid feature scaling')
    for input_width,output_width,weights,bias in zip(shape[:-1],shape[1:],model['weights'],model['biases'],strict=True):
        if len(weights)!=output_width or len(bias)!=output_width or any(len(row)!=input_width for row in weights):
            raise ValueError('Wrong layer dimensions')
        numeric.extend([value for row in weights for value in row]+bias)
    if not all(isinstance(value,(float,int)) and isfinite(value) and abs(value)<1000 for value in numeric):
        raise ValueError('Nonfinite or out-of-range neural parameters')
    return manifest,model


@lru_cache(maxsize=1)
def registered():
    try:
        return load(REGISTRY)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError):
        return None


@lru_cache(maxsize=1)
def diagnostics():
    try:
        cases=json.loads(bounded(REGISTRY/'diagnostic-cases.json',100_000))
        return {case['id']:case for case in cases}
    except (OSError, ValueError, TypeError, KeyError):
        return {}


@lru_cache(maxsize=1)
def adapter_summary():
    try:
        summary=json.loads(bounded(REGISTRY/'adapter-summary.json',220_000))
        receipt=summary['publicArtifact']
        raw=bounded(REGISTRY/'smollm2-lora-weights.json',3_000_000)
        if len(raw)==receipt['bytes'] and sha256(raw).hexdigest()==receipt['sha256']:
            return AdapterReport.model_validate(summary)
    except (OSError,ValueError,TypeError,KeyError):
        pass
    return None


@router.get('/status',response_model=Readiness)
def status():
    entry=registered()
    return {'ready':bool(entry), 'manifest':entry[0] if entry else None, 'adapter':adapter_summary(),
            'cases':[{'id':key,'title':case['title']} for key,case in diagnostics().items()]}


@router.get('/scenario/{case_id}',response_model=Advice)
def inspect(case_id: str):
    entry=registered()
    case=diagnostics().get(case_id)
    if not entry:
        raise HTTPException(503,'Neural policy artifact unavailable.')
    if not case:
        raise HTTPException(404,'Choose a published synthetic scenario.')
    state=case['state']
    begin=perf_counter()
    scores=infer(entry[1],features(state))
    proposed=max(scores,key=scores.get)
    allowed=validate_action(state,proposed)
    validation='denied' if not allowed else 'low_confidence' if scores[proposed]<entry[0]['threshold'] else 'eligible'
    return Advice(state=case['title'],instruction=state['query'],
                  candidates=[item['name'] for item in state['candidates']],proposal=proposed,
                  recommendation=proposed if validation=='eligible' else 'abstain',
                  validation=validation,latency_ms=(perf_counter()-begin)*1000,
                  scores=[Score(action=key,score=value,eligible=validate_action(state,key)) for key,value in scores.items()])
