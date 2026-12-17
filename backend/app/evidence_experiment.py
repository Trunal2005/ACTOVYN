"""Bounded, read-only evidence ranking experiment with shared server verdicts."""
from functools import lru_cache
from hashlib import sha256
import json
from math import exp, isfinite, tanh
from pathlib import Path
import re
from time import monotonic
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .evidence_policy import INSTRUCTION_TEXT, MISSING, keywords
from .knowledge.indexing import digest, terms
from .knowledge.retrieve import Query, SELECT, evidence, fetch_evidence, lexical, require_scope
from .neural_policy import bounded

router = APIRouter(prefix='/api/v1/evidence-experiment', tags=['Training Lab'])
REGISTRY = Path(__file__).resolve().parents[2] / 'ml/part19'
FEATURES = ('preview overlap', 'title overlap', 'lexical reciprocal rank', 'preview length', 'value hints',
            'remaining reads', 'observed values', 'previous result overlap', 'remaining sources')
UNITS = {'minutes': r'min(?:ute)?s?', 'litres': r'lit(?:re|er)s?|L', 'volts': r'volts?|V',
         'kilograms': r'kilograms?|kg', 'days': r'days?', 'degrees': r'degrees?|°C'}
NUMBER = r'(?<![\w.-])(\d{1,6}(?:\.\d{1,2})?)'
SENTENCES = re.compile(r'\n+|(?<=[.!?])\s+')
MAX_READS = 3


class Candidate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=120)
    preview: str = Field(min_length=1, max_length=450)


class Diagnostic(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    question: str = Field(min_length=3, max_length=240)
    candidates: list[Candidate] = Field(min_length=1, max_length=8)


class Ranking(BaseModel):
    slot: int
    score: float
    features: dict[str, float]


class DiagnosticResult(BaseModel):
    mode: Literal['live synthetic ranking'] = 'live synthetic ranking'
    validation: Literal['ranking only'] = 'ranking only'
    rankings: list[Ranking]


class PlanningFit(BaseModel):
    steps: int
    cases: int
    compact_exact: int
    spaced_exact: int
    required_exact: int


class ExperimentStatus(BaseModel):
    parameters: int
    updates: int
    train_examples: int
    artifact_bytes: int
    activation: Literal['research only'] = 'research only'
    recorded_planning_fit: PlanningFit | None = None


def recorded_planning_fit():
    try:
        report = json.loads(bounded(REGISTRY / 'evidence/adapter-training-results.json', 16_000))
        compact = report['experiments']['compact']
        spaced = report['experiments']['spaced']
        return PlanningFit(steps=spaced['optimizerSteps'], cases=spaced['uniqueTrainingExamples'],
                           compact_exact=compact['raw']['exact'], spaced_exact=spaced['raw']['exact'],
                           required_exact=report['gateExactMinimum'])
    except (OSError, KeyError, TypeError, ValueError):
        return None


@router.get('/status', response_model=ExperimentStatus)
def status():
    try:
        registered()
        manifest = json.loads(bounded(REGISTRY / 'policy-training-results.json', 100_000))
        return ExperimentStatus(parameters=manifest['parameters'], updates=manifest['updates'],
                                train_examples=manifest['trainExamples'], artifact_bytes=(REGISTRY / 'policy-weights.json').stat().st_size,
                                recorded_planning_fit=recorded_planning_fit())
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(503, 'The experimental ranker is unavailable.') from exc


def feature_vector(question, candidate, rank, budget, values, prior, remaining):
    query = keywords(question)
    coverage = lambda value: len(query & keywords(value)) / max(1, len(query))
    return (coverage(candidate.preview), coverage(candidate.title), 1 / rank if rank else 0,
            min(len(candidate.preview), 450) / 450, float(bool(re.search(r'\d', candidate.preview))),
            budget / MAX_READS, min(values, 3) / 3, coverage(prior), remaining / 8)


def load_ranker(directory, name='policy-weights.json'):
    raw = bounded(directory / name, 200_000)
    manifest = json.loads(bounded(directory / 'policy-training-results.json', 100_000))
    if sha256(raw).hexdigest() != manifest['artifacts'][name]:
        raise ValueError('Ranker digest mismatch')
    model = json.loads(raw)
    shapes = [(len(FEATURES), 12), (12, 1)] if name == 'policy-weights.json' else [(len(FEATURES), 1)]
    if model['features'] != list(FEATURES) or len(model['layers']) != len(shapes):
        raise ValueError('Unexpected ranker architecture')
    for layer, (inputs, outputs) in zip(model['layers'], shapes, strict=True):
        if len(layer['weights']) != inputs or len(layer['bias']) != outputs or any(len(row) != outputs for row in layer['weights']):
            raise ValueError('Invalid ranker tensor shape')
        if any(type(value) not in (int, float) or not isfinite(value) or abs(value) > 1000
               for row in [*layer['weights'], layer['bias']] for value in row):
            raise ValueError('Invalid ranker tensor value')
    return model


def probability(model, features):
    for index, layer in enumerate(model['layers']):
        features = [bias + sum(weight * value for weight, value in zip(column, features, strict=True))
                    for column, bias in zip(zip(*layer['weights'], strict=True), layer['bias'], strict=True)]
        if index < len(model['layers']) - 1:
            features = [tanh(value) for value in features]
    return 1 / (1 + exp(-max(-100, min(100, features[0]))))


@lru_cache(maxsize=1)
def registered():
    return load_ranker(REGISTRY)


@router.post('/rank', response_model=DiagnosticResult)
def rank(payload: Diagnostic):
    try:
        model = registered()
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(503, 'The experimental ranker is unavailable.') from exc
    rows = []
    for slot, item in enumerate(payload.candidates, 1):
        vector = feature_vector(payload.question, item, None, MAX_READS, 0, '', len(payload.candidates))
        rows.append(Ranking(slot=slot, score=probability(model, vector), features=dict(zip(FEATURES, vector, strict=True))))
    return DiagnosticResult(rankings=sorted(rows, key=lambda item: -item.score))


def measured_values(subject, unit, excerpt):
    """Resolve only scoped literal measurements. Language-model entailment is outside this narrow experiment."""
    target = keywords(subject)
    if not target or INSTRUCTION_TEXT.search(excerpt):
        return set()
    pattern = re.compile(NUMBER + rf'\s*(?:{UNITS[unit]})(?!\w)', re.I)
    values = set()
    for line in SENTENCES.split(excerpt):
        if not target <= keywords(line) or MISSING.search(line) or re.search(r'\b(?:not|rejected|proposed|hypothetical|example)\b', line, re.I):
            continue
        for match in pattern.finditer(line):
            values.add(match[1].rstrip('0').rstrip('.') if '.' in match[1] else match[1])
    return values


def closed_read(db, query, subject, unit, scorer, *, fts, seconds=2, observe=None, source_bonus=None):
    """Run ranking and passage reads in the caller's SQLite read transaction."""
    if not db.in_transaction:
        raise ValueError('The evidence experiment requires a consistent read transaction')
    if not query.source_ids or len(query.source_ids) > 8 or unit not in UNITS or not keywords(subject):
        raise HTTPException(422, 'Select one to eight explicit current sources and a measurement subject.')
    deadline = monotonic() + seconds
    clause, params = require_scope(db, query)
    previews = db.execute(SELECT + 'WHERE ' + clause + ' AND c.ordinal=0 ORDER BY c.id', params).fetchall()
    source_ids = {row['source_id'] for row in previews}
    keyword_order = lexical(db, fts, clause, params, terms(query.query), 45)
    ranks = {}
    for position, identifier in enumerate(keyword_order, 1):
        matched = fetch_evidence(db, query.collection_id, identifier, True)
        if matched.source_id in source_ids:
            ranks.setdefault(matched.source_id, position)
    seen, found, steps = set(), {}, []
    prior = ''
    for step in range(MAX_READS):
        if monotonic() >= deadline:
            return {'outcome': 'abstain', 'value': None, 'citations': [], 'steps': steps, 'timedOut': True}
        eligible = [row for row in previews if row['source_id'] not in seen]
        if not eligible or len(found) > 1:
            break
        scored = []
        for row in eligible:
            item = Candidate(title=row['display_name'][:120], preview=row['excerpt'][:450])
            vector = feature_vector(query.query, item, ranks.get(row['source_id']), MAX_READS - step, len(found), prior, len(eligible))
            bonus = source_bonus(row['source_id']) if source_bonus else 0
            scored.append((scorer(vector) + bonus, row, vector))
        if observe:
            observe([(row['source_id'], vector) for _, row, vector in scored])
        _, chosen, _ = max(scored, key=lambda item: item[0])
        source = chosen['source_id']
        seen.add(source)
        passages = db.execute(SELECT + 'WHERE s.collection_id=? AND s.id=? AND s.current=1 ORDER BY c.ordinal LIMIT 8',
                              (query.collection_id, source)).fetchall()
        prior = ' '.join(row['excerpt'] for row in passages)[:1800]
        for row in passages:
            for value in measured_values(subject, unit, row['excerpt']):
                hit = evidence(row)
                if digest(hit.excerpt) != hit.content_hash:
                    continue
                found.setdefault(value, []).append(hit.model_dump())
        steps.append({'source': source, 'passages': len(passages), 'distinctValues': len(found)})
    # A result is limited to passages actually read. Record incomplete source coverage.
    if len(found) > 1:
        return {'outcome': 'clarify', 'value': None, 'citations': [hits[0] for hits in found.values()], 'steps': steps}
    if len(found) == 1:
        value, citations = next(iter(found.items()))
        return {'outcome': 'answer', 'value': value, 'citations': citations, 'steps': steps,
                'unreadSources': len(previews) - len(seen)}
    return {'outcome': 'abstain', 'value': None, 'citations': [], 'steps': steps}
