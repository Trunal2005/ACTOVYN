"""Immutable reusable workflow definitions with fresh Action Agent authorization."""
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import Field

from .agent import Run, state as run_state, start_run, write
from .agent_policy import Id, StrictModel, fingerprint
from .agent_workflows import Context, StartWorkflow, WORKFLOWS, WorkflowId

router=APIRouter(prefix='/api/v1/templates',tags=['Teach Once'])
WORKFLOW_VERSION=1


class Create(StrictModel):
    name: str = Field(min_length=1,max_length=100)
    description: str = Field(default='',max_length=600)
    source_run: Id


class Edit(StrictModel):
    name: str = Field(min_length=1,max_length=100)
    description: str = Field(default='',max_length=600)
    expected_revision: int = Field(ge=1)


class Restore(StrictModel):
    revision: int = Field(ge=1)
    expected_revision: int = Field(ge=1)


class Replay(StrictModel):
    revision: int = Field(ge=1)
    request_id: Id
    context: Context


class Revision(StrictModel):
    id: str
    revision: int
    name: str
    description: str
    workflow: str
    workflow_version: int
    compatible: bool
    source_run: str | None
    required: list[str]
    optional: list[str]
    tools: list[str]
    fresh_approval: bool
    created_at: str


class ReplayHistory(StrictModel):
    id: str
    revision: int
    status: str
    updated_at: str
    model_calls: int


def contract(workflow):
    definition=WORKFLOWS[workflow]
    return fingerprint([definition.required,definition.optional,definition.tools,definition.writes])


def lookup(db,identifier):
    row=db.execute('SELECT * FROM workflow_templates WHERE id=?',(identifier,)).fetchone()
    if not row:
        raise HTTPException(404,'Workflow template is unavailable.')
    return row


def row_for(db,identifier,number):
    row=db.execute('SELECT * FROM workflow_template_revisions WHERE template_id=? AND revision=?',
                   (identifier,number)).fetchone()
    if not row:
        raise HTTPException(404,'Workflow template revision is unavailable.')
    return row


def describe(row):
    workflow=row['workflow']
    definition=WORKFLOWS.get(workflow)
    compatible=definition is not None and row['workflow_version']==WORKFLOW_VERSION and row['contract']==contract(workflow)
    return Revision(id=row['template_id'],revision=row['revision'],name=row['name'],description=row['description'],
                    workflow=workflow,workflow_version=row['workflow_version'],compatible=compatible,source_run=row['source_run'],
                    required=list(definition.required) if compatible else [],optional=list(definition.optional) if compatible else [],
                    tools=list(definition.tools) if compatible else [],fresh_approval=bool(compatible and definition.writes),
                    created_at=row['created_at'])


def append(db,identifier,number,name,description,workflow,version,signature,source):
    if not name.strip():
        raise HTTPException(422,'Enter a template name.')
    if number>80:
        raise HTTPException(409,'This template has reached its revision limit.')
    db.execute('''INSERT INTO workflow_template_revisions
        (template_id,revision,name,description,workflow,workflow_version,contract,source_run) VALUES(?,?,?,?,?,?,?,?)''',
        (identifier,number,name.strip(),description.strip(),workflow,version,signature,source))
    db.execute('UPDATE workflow_templates SET revision=? WHERE id=?',(number,identifier))
    return describe(row_for(db,identifier,number))


def new_template(db):
    if db.execute('SELECT count(*) FROM workflow_templates').fetchone()[0]>=60:
        raise HTTPException(409,'The template library has reached its limit.')
    identifier=uuid4().hex
    db.execute('INSERT INTO workflow_templates(id,revision) VALUES(?,0)',(identifier,))
    return identifier


class Readiness(StrictModel):
    ready: bool
    compatible_workflows: int
    contract_version: int


@router.get('/status',response_model=Readiness)
def readiness(request: Request):
    with request.app.state.knowledge.connect() as db:
        db.execute('SELECT 1 FROM workflow_template_revisions LIMIT 1').fetchone()
    return Readiness(ready=bool(WORKFLOWS),compatible_workflows=len(WORKFLOWS),contract_version=WORKFLOW_VERSION)


@router.get('',response_model=list[Revision])
def list_templates(request: Request):
    with request.app.state.knowledge.connect() as db:
        rows=db.execute('''SELECT r.* FROM workflow_template_revisions r JOIN workflow_templates t
                           ON t.id=r.template_id AND t.revision=r.revision ORDER BY t.rowid DESC''')
        return [describe(row) for row in rows]


@router.post('',response_model=Revision,status_code=201,dependencies=write)
def create(request: Request,payload: Create):
    store=request.app.state.knowledge
    run=run_state(store,payload.source_run)
    workflow=getattr(run.context,'workflow',None) or 'meeting.issue_draft'
    if run.status!='completed' or not run.plan or not run.plan.steps or workflow not in WORKFLOWS:
        raise HTTPException(409,'Choose a completed run with a validated plan.')
    with store.connect(write=True) as db:
        return append(db,new_template(db),1,payload.name,payload.description,workflow,WORKFLOW_VERSION,
                      contract(workflow),payload.source_run)


@router.get('/{identifier}/revisions',response_model=list[Revision])
def history(request: Request,identifier: Id):
    with request.app.state.knowledge.connect() as db:
        lookup(db,identifier)
        return [describe(row) for row in db.execute(
            'SELECT * FROM workflow_template_revisions WHERE template_id=? ORDER BY revision DESC',(identifier,))]


@router.put('/{identifier}',response_model=Revision,dependencies=write)
def edit(request: Request,identifier: Id,payload: Edit):
    with request.app.state.knowledge.connect(write=True) as db:
        row=lookup(db,identifier)
        if row['revision']!=payload.expected_revision:
            raise HTTPException(409,'The template changed. Reopen the current revision.')
        old=row_for(db,identifier,row['revision'])
        return append(db,identifier,row['revision']+1,payload.name,payload.description,old['workflow'],
                      old['workflow_version'],old['contract'],old['source_run'])


@router.post('/{identifier}/restore',response_model=Revision,dependencies=write)
def restore(request: Request,identifier: Id,payload: Restore):
    with request.app.state.knowledge.connect(write=True) as db:
        current=lookup(db,identifier)['revision']
        if current!=payload.expected_revision:
            raise HTTPException(409,'The template changed. Reopen the current revision.')
        row=row_for(db,identifier,payload.revision)
        return append(db,identifier,current+1,row['name'],row['description'],row['workflow'],
                      row['workflow_version'],row['contract'],row['source_run'])


@router.post('/{identifier}/duplicate',response_model=Revision,status_code=201,dependencies=write)
def duplicate(request: Request,identifier: Id,revision: int):
    with request.app.state.knowledge.connect(write=True) as db:
        row=row_for(db,identifier,revision)
        return append(db,new_template(db),1,row['name'][:94]+' copy',row['description'],row['workflow'],
                      row['workflow_version'],row['contract'],row['source_run'])


@router.delete('/{identifier}',status_code=204,dependencies=write)
def delete(request: Request,identifier: Id,revision: int):
    with request.app.state.knowledge.connect(write=True) as db:
        if lookup(db,identifier)['revision']!=revision:
            raise HTTPException(409,'The template changed. Reopen the current revision.')
        db.execute('DELETE FROM workflow_templates WHERE id=?',(identifier,))
    return Response(status_code=204)


@router.get('/{identifier}/runs',response_model=list[ReplayHistory])
def replays(request: Request,identifier: Id):
    with request.app.state.knowledge.connect() as db:
        lookup(db,identifier)
        return [dict(row) for row in db.execute('''SELECT a.id,t.revision,a.status,a.updated_at,a.model_calls
            FROM workflow_template_runs t JOIN agent_runs a ON a.id=t.run_id
            WHERE t.template_id=? ORDER BY t.rowid DESC LIMIT 50''',(identifier,))]


@router.post('/{identifier}/replay',response_model=Run,status_code=202,dependencies=write)
async def replay(request: Request,identifier: Id,payload: Replay):
    with request.app.state.knowledge.connect() as db:
        revision=describe(row_for(db,identifier,payload.revision))
    if not revision.compatible:
        raise HTTPException(409,'The workflow definition changed. Save a new template from a completed run.')
    if payload.context.workflow!=revision.workflow or payload.context.route!='direct':
        raise HTTPException(422,'Bind fresh inputs to the saved workflow in direct mode.')
    run=StartWorkflow(instruction=WORKFLOWS[payload.context.workflow].name,context=payload.context)
    return await start_run(request,run,(identifier,payload.revision,payload.request_id,fingerprint(payload.context.model_dump())))
