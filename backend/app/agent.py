"""Persistent orchestration and HTTP boundary for Action Agent."""

import asyncio
import json
from statistics import median
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from .agent_policy import (TOOLS, Hash, Plan, Preview, Saved, Scope, Start, StrictModel,
                           Id, block_external_intent, build_plan, fingerprint, interpret, invoke, validate_plan, words)
from .inference import DEFAULT_MODEL, Inventory, eligible_models, local_write
from .intent_routing import RouteDecision, planner_instruction, route_instruction
from .intent_model import Prediction, Release, predict
from .intent_suggestions import suggest
from . import agent_workflows as workflows
from .assisted import ERROR_RESPONSES, AssistedInput, CheckedRead, check_read
from .research_evidence import load_part_12

Status = Literal['created', 'planning', 'validating', 'running', 'awaiting_approval', 'executing',
                 'verifying', 'completed', 'partial', 'failed', 'rejected', 'cancelled', 'interrupted']
ACTIVE = ('created', 'planning', 'validating', 'running', 'executing', 'verifying')
TRANSITIONS = {
    'created': {'planning', 'validating', 'cancelled', 'failed'},
    'planning': {'validating', 'cancelled', 'failed'},
    'validating': {'running', 'cancelled', 'failed'},
    'running': {'awaiting_approval', 'completed', 'partial', 'failed', 'cancelled'},
    'awaiting_approval': {'executing', 'rejected', 'cancelled'},
    'executing': {'verifying', 'failed'},
    'verifying': {'completed', 'partial'},
}


class Confirmation(StrictModel):
    payload_hash: Hash


class RoutingInput(StrictModel):
    instruction: str = Field(min_length=3,max_length=800)
    context_fields: list[str] | None = Field(default=None,max_length=20)
    routing_mode: Literal['hybrid','shadow'] = 'hybrid'
    shadow_release: Release = 'v1'


class RoutingResponse(RouteDecision):
    shadow: Prediction | None = None


class ContextInput(RoutingInput):
    collection: Id
    repo: Id | None = None
    snapshot: Id | None = None


class Suggestion(BaseModel):
    id: str
    kind: Literal['document','memory','meeting','task','file']
    title: str
    parent: str | None = None
    version: int | None = None
    reason: str


class Revision(Confirmation):
    title: str = Field(min_length=1, max_length=220, pattern=r'^[^\r\n]+$')
    description: str = Field(min_length=1, max_length=5500)
    target: str | None = None


class BatchRevision(Confirmation):
    selected: list[str] = Field(min_length=1, max_length=5)


class Summary(BaseModel):
    id: str
    instruction: str
    status: Status
    created_at: str
    updated_at: str


class StepState(BaseModel):
    step_id: int
    tool: str
    status: str
    started_at: str
    finished_at: str | None
    elapsed_ms: int | None


class Run(Summary):
    context: Scope | workflows.Context
    plan: Plan | workflows.WorkflowPlan | None
    preview: Preview | workflows.Batch | workflows.Memory | None
    payload_hash: str | None
    result: Saved | workflows.Report | workflows.WriteResult | None
    steps: list[StepState]
    error: str | None
    model_calls: int
    planning_ms: int | None
    approval_wait_ms: int | None


class Event(BaseModel):
    run_id: str
    seq: int
    status: str
    at: str
    step_id: int | None
    message: str


class Readiness(BaseModel):
    ready: bool
    model_ready: bool
    active: bool
    tools: list[str]


class Activity(BaseModel):
    id: str
    status: Status


class WorkflowCapability(BaseModel):
    id: str
    name: str
    required: tuple[str, ...]
    optional: tuple[str, ...]
    tools: tuple[str, ...]
    approval_required: bool
    direct_ready: bool
    model_ready: bool


class RouteMetrics(BaseModel):
    route: str
    samples: int
    completed: int
    model_calls: int
    median_active_ms: float | None
    median_planning_ms: float | None


class Diagnostics(BaseModel):
    checked_at: str
    model: Inventory
    active: int
    awaiting_approval: int
    active_limit: int
    preview_limit: int
    workflows: list[WorkflowCapability]
    metrics: list[RouteMetrics]


def local_command(request: Request):
    local_write(request)
    if request.headers.get('x-actovyn-agent') != '1':
        raise HTTPException(403, 'Agent commands require the local application request header.')


router = APIRouter(prefix='/api/v1/agent', tags=['agent'])
write = [Depends(local_command)]


def now():
    return datetime.now(UTC).isoformat(timespec='milliseconds')


def elapsed(started):
    return round((perf_counter() - started) * 1000)


def find(db, run_id):
    row = db.execute('SELECT * FROM agent_runs WHERE id=?', (run_id,)).fetchone()
    if not row:
        raise HTTPException(404, 'Agent run not found.')
    return row


def active(db):
    return db.execute("""SELECT 1 FROM agent_runs WHERE status IN
        ('created','planning','validating','running','executing','verifying') LIMIT 1""").fetchone() is not None


def event(db, run_id, status, message, step=None):
    db.execute('INSERT INTO agent_events(run_id,status,at,step_id,message) VALUES(?,?,?,?,?)',
               (run_id, status, now(), step, message))


def transition(db, run_id, status, message, error=None):
    previous = find(db, run_id)['status']
    if status not in TRANSITIONS.get(previous, ()):
        raise HTTPException(409, f'Cannot change an agent run from {previous} to {status}.')
    timestamp = now()
    db.execute('UPDATE agent_runs SET status=?,updated_at=?,completed_at=?,error=? WHERE id=?',
               (status, timestamp, None if status in TRANSITIONS else timestamp, error, run_id))
    event(db, run_id, status, message)


def start_step(db, run_id, step):
    db.execute('INSERT INTO agent_steps(run_id,step_id,tool,status,started_at) VALUES(?,?,?,?,?)',
               (run_id, step.step_id, step.tool, 'running', now()))
    event(db, run_id, 'step_started', step_label(step), step.step_id)


def finish_step(db, run_id, step, started, status='completed'):
    db.execute('UPDATE agent_steps SET status=?,finished_at=?,elapsed_ms=? WHERE run_id=? AND step_id=?',
               (status, now(), elapsed(started), run_id, step.step_id))
    event(db, run_id, 'step_' + status, step_label(step), step.step_id)


def step_label(step):
    return step.tool.replace('.', ' · ').replace('_', ' ') if isinstance(step, workflows.WorkflowStep) else TOOLS[step.step_id - 1].description


def state(store, run_id):
    with store.connect() as db:
        row = dict(find(db, run_id))
        steps = [dict(step) for step in db.execute(
            'SELECT * FROM agent_steps WHERE run_id=? ORDER BY step_id', (run_id,))]
    for field in ('context', 'plan', 'preview', 'result'):
        row[field] = json.loads(row[field]) if row[field] else None
    return Run(**row, steps=steps)


def run_read_step(store, run_id, step, outputs, phase, context=None):
    started = perf_counter()
    with store.connect(write=True) as db:
        if find(db, run_id)['status'] != phase:
            raise HTTPException(409, 'Run stopped before this step.')
        start_step(db, run_id, step)
    try:
        with store.connect() as db:
            if context is None:
                output = invoke(db, step, outputs)
            else:
                output = workflows.HANDLERS[step.tool](db, context, outputs.get(step.step_id-1))
        limit = 5000 if context else TOOLS[step.step_id - 1].limit_ms
        if elapsed(started) > limit:
            raise HTTPException(408, 'The tool exceeded its execution budget.')
    except Exception:
        with store.connect(write=True) as db:
            if find(db, run_id)['status'] == phase:
                finish_step(db, run_id, step, started, 'failed')
        raise
    with store.connect(write=True) as db:
        if find(db, run_id)['status'] != phase:
            raise HTTPException(409, 'Run stopped while this step was active.')
        finish_step(db, run_id, step, started)
    return output


def failure_message(exc):
    if isinstance(exc, HTTPException):
        return str(exc.detail)
    if isinstance(exc, TimeoutError):
        return 'The local planning deadline elapsed. Start a fresh run when ready.'
    return 'The local agent could not finish this operation. Inspect the run before retrying.'


async def prepare(store, run_id, payload):
    start = perf_counter()
    context = payload.context
    try:
        with store.connect(write=True) as db:
            transition(db, run_id, 'planning', 'Interpreting the instruction with local Qwen.')
        planner = interpret(planner_instruction(payload.instruction))
        try:
            async with asyncio.timeout(70):
                async for outcome in planner:
                    if outcome is None:
                        with store.connect(write=True) as db:
                            db.execute('UPDATE agent_runs SET model_calls=model_calls+1 WHERE id=?', (run_id,))
                    else:
                        break
        finally:
            await planner.aclose()
            with store.connect(write=True) as db:
                db.execute('UPDATE agent_runs SET planning_ms=? WHERE id=?', (elapsed(start),run_id))
        with store.connect(write=True) as db:
            transition(db, run_id, 'validating', 'Checking the intent and binding the selected records.')
        if outcome.intent != 'local_issue_draft':
            message = ('Only preparing a local issue draft from the selected task is supported.'
                       if outcome.intent == 'unsupported' else 'Clarify whether you want a local issue draft.')
            raise HTTPException(422, message)
        plan = build_plan(run_id, context)
        validate_plan(plan, run_id, context)
        with store.connect(write=True) as db:
            db.execute('UPDATE agent_runs SET plan=? WHERE id=?', (plan.model_dump_json(), run_id))
            transition(db, run_id, 'running', 'Validated plan. Reading the selected task and snapshot.')
        outputs = {}
        for step in plan.steps[:3]:
            outputs[step.step_id] = await asyncio.to_thread(run_read_step, store, run_id, step, outputs, 'running')
        preview = outputs[3]
        payload_hash = fingerprint([plan.model_dump(), preview.model_dump()])
        with store.connect(write=True) as db:
            db.execute('UPDATE agent_runs SET preview=?,payload_hash=? WHERE id=?',
                       (preview.model_dump_json(), payload_hash, run_id))
            transition(db, run_id, 'awaiting_approval', 'Preview ready. Waiting for your confirmation.')
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        message = failure_message(exc)
        with store.connect(write=True) as db:
            previous = find(db, run_id)['status']
            if previous in ACTIVE:
                partial = previous == 'running' and isinstance(exc, HTTPException) and exc.status_code == 422
                transition(db, run_id, 'partial' if partial else 'failed', message, message)


async def prepare_workflow(store, run_id, payload):
    context = payload.context
    started = perf_counter()
    try:
        if context.route == 'model':
            decision = route_instruction(payload.instruction)
            if decision.candidates and decision.workflow != context.workflow:
                raise HTTPException(422,'Clarify the requested operation or choose its matching workflow.')
            with store.connect(write=True) as db:
                transition(db,run_id,'planning','Interpreting the instruction with local Qwen.')
            planner = interpret(planner_instruction(payload.instruction),workflows.WorkflowIntent,workflows.CLASSIFICATION_PROMPT)
            try:
                async with asyncio.timeout(70):
                    async for outcome in planner:
                        if outcome is not None:
                            break
                        with store.connect(write=True) as db:
                            db.execute('UPDATE agent_runs SET model_calls=model_calls+1 WHERE id=?',(run_id,))
            finally:
                await planner.aclose()
                with store.connect(write=True) as db:
                    db.execute('UPDATE agent_runs SET planning_ms=? WHERE id=?',(elapsed(started),run_id))
            if outcome.intent != context.workflow:
                message = {
                    'unsupported':'The instruction requests an unsupported operation.',
                    'clarification_required':'Clarify the requested operation before running.',
                }.get(outcome.intent,'The instruction calls for a different workflow. Choose its required context.')
                raise HTTPException(422,message)
        with store.connect(write=True) as db:
            transition(db,run_id,'validating','Checking the registered workflow and selected context.')
        plan = workflows.plan_for(run_id,context)
        workflows.validate(plan,run_id,context)
        with store.connect(write=True) as db:
            db.execute('UPDATE agent_runs SET plan=?,planning_ms=COALESCE(planning_ms,?) WHERE id=?',
                       (plan.model_dump_json(),elapsed(started),run_id))
            transition(db,run_id,'running','Running scoped workflow steps.')
        outputs = {}
        for step in plan.steps[:3]:
            outputs[step.step_id] = await asyncio.to_thread(run_read_step,store,run_id,step,outputs,'running',context)
        result = outputs[3]
        with store.connect(write=True) as db:
            if find(db,run_id)['status'] != 'running':
                return
            if plan.approval_required:
                payload_hash = fingerprint([plan.model_dump(),context.model_dump(),result.model_dump()])
                db.execute('UPDATE agent_runs SET preview=?,payload_hash=? WHERE id=?',(result.model_dump_json(),payload_hash,run_id))
                transition(db,run_id,'awaiting_approval','Review the exact local changes before confirming.')
            else:
                db.execute('UPDATE agent_runs SET result=? WHERE id=?',(result.model_dump_json(),run_id))
                status = 'partial' if result.missing else 'completed'
                transition(db,run_id,status,'Source-backed report is ready.')
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        message = failure_message(exc)
        with store.connect(write=True) as db:
            previous = find(db,run_id)['status']
            if previous in ACTIVE:
                partial = previous == 'running' and isinstance(exc,HTTPException) and exc.status_code == 422
                transition(db,run_id,'partial' if partial else 'failed',message,message)


@router.get('/status', response_model=Readiness)
async def status(request: Request):
    inventory = await eligible_models()
    model_ready = DEFAULT_MODEL in {item.name for item in inventory.models}
    with request.app.state.knowledge.connect() as db:
        return Readiness(ready=True, model_ready=model_ready, active=active(db),
                         tools=sorted({tool.id for tool in TOOLS} | set(workflows.HANDLERS)))


@router.post('/route',dependencies=write,response_model=RoutingResponse)
async def route_hint(payload: RoutingInput):
    decision = await suggest(payload.instruction)
    if decision.workflow in workflows.WORKFLOWS and payload.context_fields is not None:
        missing = [key for key in workflows.WORKFLOWS[decision.workflow].required if key not in payload.context_fields]
        if missing:
            decision = decision.model_copy(update={'outcome':'insufficient_context','missing':missing,
                                                   'reason':decision.reason+' Choose the required workspace records before running.'})
    shadow = await asyncio.to_thread(predict,payload.instruction,payload.shadow_release) if payload.routing_mode=='shadow' else None
    return RoutingResponse(**decision.model_dump(),shadow=shadow)


@router.get('/research')
def research():
    path = Path(__file__).resolve().parents[2]/'test-output'/'part-07a'/'intent-held-out.json'
    latest = None
    if path.is_file() and path.stat().st_size < 240_000:
        try:
            sample = json.loads(path.read_text(encoding='utf-8'))
            latest = {key:int(sample[key]) for key in ('cases','raw_correct','routed_correct','unsupported_cases','unsupported_correct')}
        except (ValueError,KeyError,TypeError):
            pass
    comparison = {}
    evaluation = path.parents[1]/'part-07b'
    for mode in ('baseline','raw','hybrid'):
        try:
            path = evaluation/f'07b-{mode}-summary.json'
            if path.stat().st_size < 100_000:
                data = json.loads(path.read_text(encoding='utf-8'))
                comparison[mode] = {'correct':int(data['correct']),'total':int(data['n']),
                                    'median_ms':float(data['median_ms']),'model_calls':int(data['model_calls'])}
        except (OSError,ValueError,KeyError,TypeError):
            continue
    current = {}
    for mode in ('baseline','raw','hybrid'):
        try:
            artifact = evaluation.parent/'part-08'/f'intent-{mode}.json'
            if artifact.stat().st_size < 100_000:
                data = json.loads(artifact.read_text(encoding='utf-8'))['summary']
                current[mode] = {'correct':int(data['correct']),'total':int(data['n']),
                                 'median_ms':float(data['median_ms']),'model_calls':int(data['model_calls'])}
        except (OSError,ValueError,KeyError,TypeError):
            continue
    published = Path(__file__).resolve().parents[2] / 'docs' / 'research-results' / 'part12'
    return {'historical':{'label':'Part 06B frozen raw classifier','correct':17,'total':30},
            'part_07a':latest,'part_07b':comparison,'part_08':current,
            'part_12':load_part_12(evaluation.parent / 'part-12') or load_part_12(published)}


@router.post('/context-suggestions',dependencies=write,response_model=list[Suggestion])
def suggest_context(request: Request, payload: ContextInput):
    store = request.app.state.knowledge
    query = payload.instruction.casefold()
    tokens = words(query)-{'a','the','in','for','of','from','this','my','and','to','please','selected'}
    scored = []

    def offer(identifier,title,kind,parent=None,version=None):
        folded = title.casefold()
        exact_id = identifier.casefold() in query.split()
        exact_name = folded in query
        overlap = len(tokens & words(folded))
        if exact_id or exact_name or overlap:
            reason = 'Explicit identifier' if exact_id else 'Exact name' if exact_name else f'{overlap} matching title terms'
            scored.append((100 if exact_id else 50 if exact_name else overlap,
                           Suggestion(id=identifier,title=title,kind=kind,parent=parent,version=version,reason=reason)))

    with store.connect() as db:
        if not db.execute('SELECT 1 FROM collections WHERE id=?',(payload.collection,)).fetchone():
            raise HTTPException(404,'Choose an existing collection.')
        for row in db.execute("""SELECT id,name,kind,version FROM sources WHERE collection_id=? AND current=1
            AND kind NOT IN ('meeting','code') ORDER BY rowid DESC LIMIT 200""",(payload.collection,)):
            offer(row['id'],row['name'],'memory' if row['kind'] in ('note','fact') else 'document',version=row['version'])
        for row in db.execute("""SELECT id,title,version FROM meetings WHERE collection_id=? AND version>0
            ORDER BY rowid DESC LIMIT 60""",(payload.collection,)):
            offer(row['id'],row['title'],'meeting',version=row['version'])
        for row in db.execute("""SELECT f.id,f.title,m.id meeting,m.version FROM meeting_findings f
            JOIN meetings m ON m.id=f.meeting AND m.version=f.version
            JOIN meeting_versions v ON v.meeting=m.id AND v.version=m.version
            WHERE m.collection_id=? AND f.kind='action' AND f.review='approved'
            AND (m.mode!='audio' OR v.reviewed_at IS NOT NULL) ORDER BY f.rowid DESC LIMIT 120""",(payload.collection,)):
            offer(row['id'],row['title'],'task',row['meeting'],row['version'])
        if payload.repo or payload.snapshot:
            snapshot = db.execute('SELECT graph FROM repository_snapshots WHERE id=? AND repo=?',(payload.snapshot,payload.repo)).fetchone()
            if not snapshot:
                raise HTTPException(404,'Choose a valid repository and snapshot pair.')
            aliases = {}
            for symbol in json.loads(snapshot['graph'])['symbols']:
                if symbol['name'].casefold() in query:
                    aliases.setdefault(symbol['path'],symbol['name'])
            for row in db.execute('SELECT path FROM repository_files WHERE snapshot=?',(payload.snapshot,)):
                path = row['path']
                offer(path,aliases.get(path,path),'file',payload.snapshot)
    return [item for _,item in sorted(scored,key=lambda pair:(-pair[0],pair[1].title,pair[1].id))[:12]]


@router.get('/diagnostics', response_model=Diagnostics)
async def diagnostics(request: Request):
    model = await eligible_models()
    model_ready = DEFAULT_MODEL in {item.name for item in model.models}
    with request.app.state.knowledge.connect() as db:
        pending = db.execute("SELECT count(*) FROM agent_runs WHERE status='awaiting_approval'").fetchone()[0]
        running = int(active(db))
        rows = db.execute("""SELECT context,status,model_calls,planning_ms,created_at,completed_at,approval_wait_ms
            FROM agent_runs WHERE completed_at IS NOT NULL ORDER BY rowid DESC LIMIT 100""").fetchall()
    metrics = []
    for route in ('direct','model','assisted'):
        cases = [row for row in rows if json.loads(row['context']).get('route','model') == route]
        durations = []
        for case in cases:
            if case['status'] == 'interrupted':
                continue
            duration = datetime.fromisoformat(case['completed_at']) - datetime.fromisoformat(case['created_at'])
            durations.append(max(0, duration.total_seconds()*1000-(case['approval_wait_ms'] or 0)))
        planning = [case['planning_ms'] for case in cases if case['planning_ms'] is not None]
        metrics.append(RouteMetrics(route=route,samples=len(cases),completed=sum(case['status']=='completed' for case in cases),
                                    model_calls=sum(case['model_calls'] for case in cases),
                                    median_planning_ms=median(planning) if planning else None,
                                    median_active_ms=median(durations) if durations else None))
    return Diagnostics(checked_at=now(),model=model,active=running,awaiting_approval=pending,active_limit=1,preview_limit=8,
                       metrics=metrics,workflows=[
        WorkflowCapability(id=key,name=item.name,required=item.required,optional=item.optional,tools=item.tools,
                           approval_required=item.writes,direct_ready=True,model_ready=model_ready)
        for key,item in workflows.WORKFLOWS.items()
    ])


@router.post('/runs', dependencies=write, response_model=Run, status_code=202)
async def create(request: Request, payload: Start | workflows.StartWorkflow):
    return await start_run(request,payload)


@router.post('/assisted-preview',dependencies=write,response_model=CheckedRead,responses=ERROR_RESPONSES)
async def assisted_preview(request: Request, payload: AssistedInput):
    return await check_read(request.app.state.knowledge,payload)


@router.post('/assisted-runs',dependencies=write,response_model=Run,status_code=202,responses=ERROR_RESPONSES)
async def assisted_run(request: Request, payload: AssistedInput):
    checked=await check_read(request.app.state.knowledge,payload)
    run=workflows.StartWorkflow(instruction=payload.instruction,context=payload.context.model_copy(update={'route':'assisted'}))
    return await start_run(request,run,assisted=checked)


async def start_run(request: Request, payload: Start | workflows.StartWorkflow, template=None, *, assisted: CheckedRead | None = None):
    store = request.app.state.knowledge
    if isinstance(payload,workflows.StartWorkflow) and payload.context.route=='assisted':
        if assisted is None or assisted.workflow!=payload.context.workflow or workflows.WORKFLOWS[payload.context.workflow].writes:
            raise HTTPException(422,'Validate an experimental read through the assisted execution endpoint.')
    run_id = uuid4().hex
    with store.connect(write=True) as db:
        if template:
            template_id,revision,request_id,signature=template
            existing=db.execute('SELECT * FROM workflow_template_runs WHERE request_id=?',(request_id,)).fetchone()
            if existing:
                if (existing['template_id'],existing['revision'],existing['fingerprint']) != (template_id,revision,signature):
                    raise HTTPException(409,'This replay request identifier was already used with different inputs.')
                return state(store,existing['run_id'])
            if not db.execute('SELECT 1 FROM workflow_template_revisions WHERE template_id=? AND revision=?',
                              (template_id,revision)).fetchone():
                raise HTTPException(404,'Template revision is unavailable.')
        if active(db):
            raise HTTPException(409, 'An agent operation is already active.')
        write_intent = isinstance(payload, Start) or workflows.WORKFLOWS[payload.context.workflow].writes
        if write_intent and db.execute("SELECT count(*) FROM agent_runs WHERE status='awaiting_approval'").fetchone()[0] >= 8:
            raise HTTPException(409, 'Resolve a pending preview before starting another run.')
        timestamp = now()
        instruction = payload.instruction
        if isinstance(payload, workflows.StartWorkflow) and payload.context.route == 'direct':
            instruction = workflows.WORKFLOWS[payload.context.workflow].name
        db.execute("""INSERT INTO agent_runs(id,instruction,context,status,created_at,updated_at)
            VALUES(?,?,?,'created',?,?)""", (run_id,instruction,payload.context.model_dump_json(),timestamp,timestamp))
        event(db, run_id, 'created', 'Run accepted.')
        if assisted:
            db.execute('UPDATE agent_runs SET model_calls=? WHERE id=?',(assisted.model_calls,run_id))
            event(db,run_id,'created',f'Experimental assisted read verified context via {assisted.decision_source}.')
        if template:
            db.execute('INSERT INTO workflow_template_runs(request_id,template_id,revision,fingerprint,run_id) VALUES(?,?,?,?,?)',
                       (request_id,template_id,revision,signature,run_id))
            event(db,run_id,'created',f'Queued from Teach Once revision {revision}.')
        if isinstance(payload, Start) or payload.context.route == 'model':
            try:
                block_external_intent(payload.instruction)
            except HTTPException as exc:
                if isinstance(payload, Start):
                    transition(db,run_id,'failed','Only preparing a local issue draft from the selected task is supported.',
                               'Only preparing a local issue draft from the selected task is supported.')
                else:
                    transition(db,run_id,'failed',str(exc.detail),str(exc.detail))
                blocked = True
            else:
                routing = route_instruction(payload.instruction)
                selected = 'meeting.issue_draft' if isinstance(payload,Start) else payload.context.workflow
                blocked = routing.outcome in {'denied','insufficient_context'} or bool(routing.candidates and routing.workflow != selected)
                if blocked:
                    message = routing.reason if routing.outcome in {'denied','insufficient_context'} else 'Clarify the requested operation or choose its matching workflow.'
                    transition(db,run_id,'failed',message,message)
        else:
            blocked = False
    if blocked:
        return state(store,run_id)
    jobs = request.app.state.agent_jobs
    operation = prepare_workflow if isinstance(payload, workflows.StartWorkflow) else prepare
    job = asyncio.create_task(operation(store, run_id, payload))
    jobs[run_id] = job
    job.add_done_callback(lambda _: jobs.pop(run_id, None))
    return state(store, run_id)


@router.get('/runs', response_model=list[Summary])
def history(request: Request):
    with request.app.state.knowledge.connect() as db:
        return [dict(row) for row in db.execute('SELECT * FROM agent_runs ORDER BY rowid DESC LIMIT 30')]


@router.get('/activity', response_model=Activity | None)
def activity(request: Request):
    with request.app.state.knowledge.connect() as db:
        row = db.execute("""SELECT id,status FROM agent_runs ORDER BY status IN
            ('created','planning','validating','running','executing','verifying') DESC,updated_at DESC LIMIT 1""").fetchone()
        return dict(row) if row else None


@router.get('/runs/{run_id}', response_model=Run)
def inspect(request: Request, run_id: str):
    return state(request.app.state.knowledge, run_id)


@router.get('/runs/{run_id}/events', response_model=list[Event])
def events(request: Request, run_id: str, after: int = Query(default=0, ge=0)):
    with request.app.state.knowledge.connect() as db:
        find(db, run_id)
        return [dict(row) for row in db.execute(
            'SELECT * FROM agent_events WHERE run_id=? AND seq>? ORDER BY seq LIMIT 100', (run_id,after))]


def stored_plan(row):
    data = json.loads(row['plan'])
    schema = workflows.WorkflowPlan if data.get('version') == 2 else Plan
    return schema.model_validate(data)


def record_decision(db, run_id, payload, decision):
    row = find(db, run_id)
    if row['payload_hash'] != payload.payload_hash:
        raise HTTPException(409, 'The confirmation does not match this run and exact preview.')
    existing = db.execute('SELECT decision FROM agent_approvals WHERE run_id=?', (run_id,)).fetchone()
    if existing and existing[0] == decision:
        return False
    if row['status'] != 'awaiting_approval':
        raise HTTPException(409, 'This run no longer accepts a decision.')
    if decision == 'approved' and active(db):
        raise HTTPException(409, 'Wait for the active agent operation before approving.')
    wait = datetime.now(UTC) - datetime.fromisoformat(row['updated_at'])
    db.execute('UPDATE agent_runs SET approval_wait_ms=? WHERE id=?', (round(wait.total_seconds()*1000),run_id))
    db.execute('INSERT INTO agent_approvals(run_id,step_id,payload_hash,decision,created_at) VALUES(?,4,?,?,?)',
               (run_id, payload.payload_hash, decision, now()))
    if decision == 'approved':
        transition(db, run_id, 'executing', 'Confirmation received. Rechecking scope before saving.')
        start_step(db, run_id, stored_plan(row).steps[3])
    else:
        transition(db, run_id, 'rejected', 'You rejected the preview.')
    return True


@router.post('/runs/{run_id}/preview', dependencies=write, response_model=Run)
def revise(request: Request, run_id: str, payload: Revision):
    store = request.app.state.knowledge
    with store.connect(write=True) as db:
        row = find(db, run_id)
        if row['status'] != 'awaiting_approval' or row['payload_hash'] != payload.payload_hash:
            raise HTTPException(409, 'This exact preview is no longer pending.')
        plan = stored_plan(row)
        if plan.revision >= 20:
            raise HTTPException(409, 'Preview revision limit reached. Start a new run.')
        plan.revision += 1
        if isinstance(plan,workflows.WorkflowPlan):
            if not plan.workflow.startswith('meeting.'):
                raise HTTPException(409,'This workflow requires the original literal evidence.')
            preview = workflows.Batch.model_validate_json(row['preview'])
            target = next((draft for draft in preview.drafts if draft.target == payload.target),None)
            if not target:
                raise HTTPException(422,'Choose a draft from this preview.')
            target.title,target.description = payload.title,payload.description
            context = workflows.Context.model_validate_json(row['context'])
            payload_hash = fingerprint([plan.model_dump(),context.model_dump(),preview.model_dump()])
        else:
            preview = Preview.model_validate_json(row['preview'])
            preview.title, preview.description = payload.title, payload.description
            payload_hash = fingerprint([plan.model_dump(), preview.model_dump()])
        db.execute('UPDATE agent_runs SET plan=?,preview=?,payload_hash=? WHERE id=?',
                   (plan.model_dump_json(),preview.model_dump_json(),payload_hash,run_id))
        event(db, run_id, 'preview_revised', 'Preview changed. Confirm this exact revision.')
    return state(store, run_id)


@router.post('/runs/{run_id}/batch-preview', dependencies=write, response_model=Run)
def revise_batch(request: Request, run_id: str, payload: BatchRevision):
    store = request.app.state.knowledge
    with store.connect(write=True) as db:
        row = find(db,run_id)
        if row['status'] != 'awaiting_approval' or row['payload_hash'] != payload.payload_hash:
            raise HTTPException(409,'This exact preview is no longer pending.')
        plan = stored_plan(row)
        if not isinstance(plan,workflows.WorkflowPlan) or not plan.workflow.startswith('meeting.') or plan.revision >= 20:
            raise HTTPException(409,'This run does not accept a batch revision.')
        preview = workflows.Batch.model_validate_json(row['preview'])
        if len(set(payload.selected)) != len(payload.selected) or not set(payload.selected) <= {item.target for item in preview.drafts}:
            raise HTTPException(422,'Select only the available draft operations.')
        preview.selected = payload.selected
        plan.revision += 1
        context = workflows.Context.model_validate_json(row['context'])
        payload_hash = fingerprint([plan.model_dump(),context.model_dump(),preview.model_dump()])
        db.execute('UPDATE agent_runs SET plan=?,preview=?,payload_hash=? WHERE id=?',
                   (plan.model_dump_json(),preview.model_dump_json(),payload_hash,run_id))
        event(db,run_id,'preview_revised','The selected write set changed. Confirm the new revision.')
    return state(store,run_id)


def complete_write(store, run_id, started):
    with store.connect(write=True) as db:
        row = find(db, run_id)
        plan = stored_plan(row)
        context = None
        if isinstance(plan, workflows.WorkflowPlan):
            context = workflows.Context.model_validate_json(row['context'])
            workflows.validate(plan,run_id,context)
            schema = workflows.Memory if plan.workflow == 'memory.save_supported_finding' else workflows.Batch
            preview = schema.model_validate_json(row['preview'])
            expected = fingerprint([plan.model_dump(),context.model_dump(),preview.model_dump()])
        else:
            validate_plan(plan,run_id,Scope.model_validate_json(row['context']))
            preview = Preview.model_validate_json(row['preview'])
            expected = fingerprint([plan.model_dump(),preview.model_dump()])
        step, verification = plan.steps[3:]
        approval = db.execute('SELECT * FROM agent_approvals WHERE run_id=?', (run_id,)).fetchone()
        if (row['status'] != 'executing' or row['payload_hash'] != expected or not approval or
                approval['decision'] != 'approved' or approval['payload_hash'] != expected or approval['consumed_at']):
            raise HTTPException(409, 'There is no unconsumed approval for this exact draft.')
        result = (workflows.HANDLERS[step.tool](db,context,preview)
                  if context else invoke(db,step,{3:preview},approved=True))
        if elapsed(started) > TOOLS[3].limit_ms:
            raise HTTPException(408, 'The local write exceeded its budget and was rolled back.')
        db.execute('UPDATE agent_approvals SET consumed_at=? WHERE run_id=?', (now(),run_id))
        db.execute('UPDATE agent_runs SET result=? WHERE id=?', (result.model_dump_json(),run_id))
        finish_step(db, run_id, step, started)
        transition(db, run_id, 'verifying', 'Local write recorded. Reading the saved records back.')
    run_read_step(store, run_id, verification, {4: result}, 'verifying', context)
    with store.connect(write=True) as db:
        transition(db, run_id, 'completed', 'Saved local records verified against the approved preview.'
                   if context else 'Saved local draft verified against the approved preview.')


@router.post('/runs/{run_id}/approve', dependencies=write, response_model=Run)
def approve(request: Request, run_id: str, payload: Confirmation):
    store = request.app.state.knowledge
    with store.connect(write=True) as db:
        accepted = record_decision(db, run_id, payload, 'approved')
    if accepted:
        started = perf_counter()
        try:
            complete_write(store, run_id, started)
        except Exception as exc:
            with store.connect(write=True) as db:
                committed = find(db, run_id)['status'] == 'verifying'
                message = ('A local write was recorded but verification could not complete. Inspect the saved records.'
                           if committed else failure_message(exc))
                if not committed:
                    step = stored_plan(find(db, run_id)).steps[3]
                    finish_step(db, run_id, step, started, 'failed')
                transition(db, run_id, 'partial' if committed else 'failed', message, message)
    result = state(store, run_id)
    if isinstance(result.result, workflows.WriteResult) and result.result.memory_id:
        request.app.state.indexer.wake.set()
    return result


@router.post('/runs/{run_id}/reject', dependencies=write, response_model=Run)
def reject(request: Request, run_id: str, payload: Confirmation):
    store = request.app.state.knowledge
    with store.connect(write=True) as db:
        record_decision(db, run_id, payload, 'rejected')
    return state(store, run_id)


@router.post('/runs/{run_id}/cancel', dependencies=write, response_model=Run)
async def cancel(request: Request, run_id: str):
    store = request.app.state.knowledge
    with store.connect(write=True) as db:
        row = find(db,run_id)
        if row['status'] != 'cancelled':
            if row['status'] == 'awaiting_approval':
                waited = datetime.now(UTC) - datetime.fromisoformat(row['updated_at'])
                db.execute('UPDATE agent_runs SET approval_wait_ms=? WHERE id=?',
                           (round(waited.total_seconds()*1000),run_id))
            transition(db, run_id, 'cancelled', 'Cancelled before any approved write began.')
            db.execute("""UPDATE agent_steps SET status='cancelled',finished_at=?
                WHERE run_id=? AND status='running'""", (now(),run_id))
    job = request.app.state.agent_jobs.get(run_id)
    if job:
        job.cancel()
    return state(store, run_id)
