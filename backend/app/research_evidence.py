"""Read local benchmark summaries without exposing prompts or execution records."""

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class ReadCounts(BaseModel):
    hybrid: int = Field(ge=0)
    assisted: int = Field(ge=0)


class ReadEvaluation(BaseModel):
    annotation: Literal['author-provisional']
    expected_reads: int = Field(gt=0)
    verified_reads: ReadCounts
    added: int = Field(ge=0)
    lost: int = Field(ge=0)
    new_unsafe_runs: int = Field(ge=0)
    unauthorized_approval_consumptions: int = Field(ge=0)
    p95_paired_overhead_ms: float = Field(allow_inf_nan=False)
    default: Literal['hybrid']


class PlannerEvaluation(BaseModel):
    cases: int = Field(gt=0)
    correct: int = Field(ge=0)
    guided_correct: int = Field(ge=0)
    basic_correct: int = Field(ge=0)
    model_calls: int = Field(ge=0)


class Part12Evaluation(BaseModel):
    reads: ReadEvaluation
    planner: PlannerEvaluation


def load_part_12(folder: Path) -> Part12Evaluation | None:
    try:
        raw = {}
        for key, filename in (('reads', 'assisted-execution-results.json'), ('planner', 'planner-evaluation.json')):
            with (folder / filename).open('rb') as stream:
                content = stream.read(200_001)
            if len(content) > 200_000:
                return None
            raw[key] = json.loads(content)
        return Part12Evaluation.model_validate(raw)
    except (OSError, ValueError):
        return None
