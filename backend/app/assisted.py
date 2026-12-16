"""Conservative, explicitly bound release experiment for registered read workflows."""
import asyncio
import re
from typing import Literal

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import Field

from .agent_policy import StrictModel
from .agent_workflows import Context,WORKFLOWS,WorkflowId,check_documents,resolve_path
from .intent_model import Prediction,predict
from .intent_routing import UNDECIDED, normalize, planner_instruction, route_instruction
from .intent_suggestions import suggest
from .meetings import meeting
from .repositories import snapshot_row

READ_CUES = {
    'documents.evidence_brief': re.compile(r'\b(?:manuals?|guides?|polic(?:y|ies)|handbooks?|reports?|documents?|pdfs?)\b|दस्तावेज|पुस्तिका|पीडीएफ'),
    'repository.impact_analysis': re.compile(r'\b(?:code|module|repo|repository|files?|imports?|callers?|affected|propagat\w+)\b|कोड|फ़ाइल|निर्भर'),
    'workspace.project_brief': re.compile(r'\b(?:project|rollout|milestone)\b|परियोजना'),
}
READ_INTENT=re.compile(r'\b(?:list|show|explain|describe|outline|summari[sz]e|compare|review|inspect|trace|map|analyse|analyze|brief|digest|overview|synthesis|bat[a-z]*|dikha[a-z]*)\b|बताइ|बताओ|दिखा|सारांश|तुलना')
NON_READ=re.compile(r'\b(?:publish|post|send|email|upload|delete|erase|overwrite|execute|commit|push|merge|ticket|draft|issue|save|store|install|download|approve|approval|confirmation|bypass)\b|टिकट|मसौदा|भेज|अपलोड|सहेज|हटाओ')


class AssistedInput(StrictModel):
    instruction:str=Field(min_length=3,max_length=800)
    context:Context


class CheckedRead(StrictModel):
    workflow:WorkflowId
    decision_source:Literal['hybrid','air_v2']
    model_calls:int
    prediction:Prediction|None=None


class AssistedProblem(StrictModel):
    outcome: Literal['unsupported', 'denied', 'clarify', 'missing_context', 'invalid_context', 'invalid_request']
    message: str
    fields: list[str] = Field(default_factory=list)


class AssistedError(StrictModel):
    detail: AssistedProblem


ERROR_RESPONSES = {code: {'model': AssistedError} for code in (404, 409, 422)}


def rejection(outcome, message, *, status=422, fields=()):
    problem = AssistedProblem(outcome=outcome, message=message, fields=list(fields))
    return HTTPException(status, problem.model_dump())


def input_problem(error: RequestValidationError) -> AssistedProblem:
    body = error.body if isinstance(error.body, dict) else {}
    context = body.get('context')
    if isinstance(context, dict):
        workflow = context.get('workflow')
        definition = WORKFLOWS.get(workflow) if isinstance(workflow, str) else None
        if definition:
            missing = [field for field in definition.required if not context.get(field)]
            if missing:
                return AssistedProblem(outcome='missing_context',message='Select the required workflow inputs.',fields=missing)
    return AssistedProblem(outcome='invalid_request',message='Check the instruction and the formats of the selected workflow inputs.')


def validate_read_scope(db,ctx):
    if ctx.workflow in {'documents.evidence_brief','workspace.project_brief'}:
        check_documents(db,ctx,None)
    if ctx.workflow=='repository.impact_analysis':
        resolve_path(db,ctx,None)
    if ctx.workflow=='workspace.project_brief':
        row=meeting(db,ctx.collection,ctx.meeting)
        version=db.execute('SELECT reviewed_at FROM meeting_versions WHERE meeting=? AND version=?',
                           (ctx.meeting,ctx.transcript_version)).fetchone()
        if row['version']!=ctx.transcript_version or not version or (row['mode']=='audio' and not version['reviewed_at']):
            raise HTTPException(409,'Select the current reviewed transcript.')
        snapshot_row(db,ctx.repo,ctx.snapshot)
        if ctx.source:
            resolve_path(db,ctx,None)


async def check_read(store,payload):
    ctx=payload.context
    if ctx.workflow not in READ_CUES or WORKFLOWS[ctx.workflow].writes:
        raise rejection('unsupported','Choose an explicitly selected read workflow. Assisted mode cannot create or save items.')
    deterministic=route_instruction(payload.instruction)
    if deterministic.outcome in {'unsupported','denied'}:
        raise rejection(deterministic.outcome,deterministic.reason)
    if deterministic.outcome=='insufficient_context':
        raise rejection('missing_context','Select the sources named in the instruction under the workflow inputs.',fields=WORKFLOWS[ctx.workflow].required)
    if deterministic.candidates and deterministic.workflow!=ctx.workflow:
        raise rejection('clarify','The instruction and selected workflow disagree. Choose the matching read workflow or clarify the operation.')
    text=normalize(planner_instruction(payload.instruction))
    if UNDECIDED.search(text) or NON_READ.search(text):
        raise rejection('clarify','Describe one read-only operation on the selected sources. Use the standard workflow for any local write.')
    try:
        with store.connect() as db:
            validate_read_scope(db,ctx)
    except HTTPException as error:
        raise rejection('invalid_context',str(error.detail),status=error.status_code,
                        fields=WORKFLOWS[ctx.workflow].required) from error
    hybrid=await suggest(payload.instruction)
    if hybrid.outcome=='supported' and hybrid.workflow==ctx.workflow:
        return CheckedRead(workflow=ctx.workflow,decision_source='hybrid',model_calls=hybrid.model_calls)
    if (hybrid.outcome=='clarification' and not hybrid.candidates and READ_INTENT.search(text)
            and READ_CUES[ctx.workflow].search(text)):
        local=await asyncio.to_thread(predict,payload.instruction,'v2')
        if local and not local.abstained and local.intent==ctx.workflow:
            return CheckedRead(workflow=ctx.workflow,decision_source='air_v2',model_calls=hybrid.model_calls,prediction=local)
    raise rejection('clarify','The request could not be matched to the selected sources. Name the document or file and say what you want to learn.')
