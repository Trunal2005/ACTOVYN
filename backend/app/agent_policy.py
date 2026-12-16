"""Typed plans and application tools for the bounded local draft workflow."""

import json
import re
from dataclasses import dataclass
from hashlib import sha256
from typing import Annotated, Callable, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .inference import DEFAULT_MODEL, api_client, eligible_models, model_slot
from .intent_routing import external_effect
from .knowledge.retrieve import fetch_evidence
from .meetings import Draft, action, persist_draft, require_draft_approval
from .repositories import snapshot_row


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, str_strip_whitespace=True)


Id = Annotated[str, StringConstraints(pattern=r'^[a-zA-Z0-9_-]{1,80}$')]
Hash = Annotated[str, StringConstraints(pattern=r'^[a-f0-9]{64}$')]
SourceQuery = Annotated[str, StringConstraints(min_length=1, max_length=180)]


class Scope(StrictModel):
    collection: Id
    meeting: Id
    task: Id
    transcript_version: int = Field(ge=1)
    repo: Id
    snapshot: Id
    source: SourceQuery | None = None


class Start(StrictModel):
    instruction: str = Field(min_length=3, max_length=800)
    context: Scope


class Intent(StrictModel):
    intent: Literal['local_issue_draft', 'unsupported', 'clarification_required']


def block_external_intent(instruction):
    if external_effect(instruction):
        raise HTTPException(422, 'The instruction requests an unsupported external or executable operation.')


class Step(StrictModel):
    step_id: int
    tool: str
    arguments: Scope
    depends_on: list[int]
    result_type: str


class Plan(StrictModel):
    run_id: Id
    revision: int = Field(default=1, ge=1, le=20)
    intent: Literal['local_issue_draft'] = 'local_issue_draft'
    approval_required: Literal[True] = True
    steps: list[Step] = Field(max_length=6)


class Task(StrictModel):
    meeting_title: str
    title: str
    quote: str
    evidence_id: str
    owner: str | None
    deadline: str | None
    revision: Hash
    updating: bool


class Source(StrictModel):
    repo: Id
    snapshot: Id
    path: str
    symbol: str | None
    line: int = Field(ge=1)
    digest: str


class Preview(StrictModel):
    operation: Literal['create', 'update']
    target: Id
    task: Task
    source: Source
    title: str
    description: str

    def draft(self):
        return Draft(text=f'{self.title}\n\n{self.description}')


class Saved(StrictModel):
    draft_id: Id
    meeting: Id
    transcript_version: int
    preview: Preview


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def fingerprint(value):
    return sha256(canonical(value).encode()).hexdigest()


async def interpret(instruction, schema=Intent, classification_prompt=None):
    inventory = await eligible_models()
    if DEFAULT_MODEL not in {item.name for item in inventory.models}:
        raise HTTPException(503, 'The pinned local Qwen model is unavailable.')
    raw = None
    for _ in range(2):
        yield None
        prompt = (
            'Classify the requested operation for this local-only app. Use exactly one of these labels.\n'
            'local_issue_draft: The user wants to draft, prepare, or write up a ticket or issue from the '
            'selected task. Every draft is local by default, even when the word local is omitted. '
            'Finding related code as part of drafting is supported. '
            'Example: "Draft a ticket for this action and cite the matching file."\n'
            'unsupported: The user explicitly asks to publish, submit to GitHub, upload, run commands, '
            'modify other records, or do another clear operation. '
            'Example: "Post this issue to GitHub."\n'
            'clarification_required: No operation is clear. Example: "Can you handle this?"\n'
            'Return a JSON object with the intent label.'
        )
        if raw is not None:
            prompt += ' Your previous response had an invalid format. Return only a JSON object with intent.'
        if classification_prompt:
            prompt = classification_prompt
        async with model_slot, api_client() as client:
            response = await client.post('/api/chat', json={
                'model': DEFAULT_MODEL, 'stream': False, 'think': False, 'keep_alive': '30s',
                'format': schema.model_json_schema(),
                'options': {'num_ctx': 2048, 'num_predict': 72, 'temperature': 0, 'num_gpu': 0, 'num_thread': 6},
                'messages': [{'role': 'system', 'content': prompt}, {'role': 'user', 'content': instruction}],
            })
            response.raise_for_status()
            data = response.json()
            raw = data.get('message', {}).get('content', '')
        if data.get('done'):
            try:
                intent = schema.model_validate_json(raw)
            except ValueError:
                continue
            yield intent
            return
    raise HTTPException(422, 'The local model did not return a valid intent.')


def approved_task(db, context: Scope) -> Task:
    item = action(db, context.collection, context.meeting, context.task)
    require_draft_approval(item)
    if item['version'] != context.transcript_version:
        raise HTTPException(409, 'The transcript changed. Select the current approved task.')
    evidence = fetch_evidence(db, context.collection, item['evidence_id'], current=True)
    linked = db.execute("""SELECT v.source_id,m.title FROM meeting_versions v JOIN meetings m ON m.id=v.meeting
        WHERE v.meeting=? AND v.version=?""",
                        (context.meeting, context.transcript_version)).fetchone()
    if evidence.source_id != linked[0] or ' '.join(item['quote'].split()) not in ' '.join(evidence.excerpt.split()):
        raise HTTPException(409, 'The task quotation could not be verified against its current transcript.')
    snapshot = snapshot_row(db, context.repo, context.snapshot)
    return Task(meeting_title=linked['title'], title=item['title'], quote=item['quote'], owner=item['owner'], deadline=item['deadline'],
                evidence_id=item['evidence_id'], updating=item['draft'] is not None,
                revision=fingerprint([dict(item), snapshot['fingerprint']]))


def words(value):
    return set(re.findall(r'[^\W_]+', re.sub(r'([a-z])([A-Z])', r'\1 \2', value).casefold()))


def lookup_source(db, context: Scope, task: Task) -> Source:
    snapshot = snapshot_row(db, context.repo, context.snapshot)
    files = {row['path']: row['digest'] for row in db.execute(
        'SELECT path,digest FROM repository_files WHERE snapshot=?', (context.snapshot,))}
    symbols = [(item['path'], item['name'], item['line']) for item in json.loads(snapshot['graph'])['symbols']]
    locations = symbols + [(path, None, 1) for path in files]
    if context.source:
        selected = context.source.casefold()
        matches = [entry for entry in locations if (entry[1] or entry[0]).casefold() == selected or
                   (entry[1] and f'{entry[0]}::{entry[1]}'.casefold() == selected)]
    else:
        task_words = words(task.title + ' ' + task.quote)
        scored = [(len(task_words & words(name or path.rsplit('/', 1)[-1].rsplit('.', 1)[0])), entry)
                  for entry in locations for path, name, _ in [entry]]
        best = max((score for score, _ in scored), default=0)
        matches = [entry for score, entry in scored if best >= 2 and score == best]
    if len(matches) != 1:
        raise HTTPException(422, 'No unique source was resolved in the selected snapshot. Supply an exact file or symbol.')
    path, symbol, line = matches[0]
    row = db.execute('SELECT content FROM repository_files WHERE snapshot=? AND path=?',
                     (context.snapshot, path)).fetchone()
    if row is None or not 1 <= line <= max(1, len(row[0].splitlines())):
        raise HTTPException(409, 'The indexed source location is unavailable.')
    return Source(repo=context.repo, snapshot=context.snapshot, path=path, symbol=symbol, line=line, digest=files[path])


def prepare_draft(db, context: Scope, task: Task, source: Source) -> Preview:
    title = ' '.join(task.title.split())
    details = [f'Transcript evidence: {task.quote}']
    if task.owner:
        details.append(f'Owner: {task.owner}')
    if task.deadline:
        details.append(f'Deadline: {task.deadline}')
    details.append(f'Repository source: {source.path}:{source.line}' + (f' ({source.symbol})' if source.symbol else ''))
    preview = Preview(operation='update' if task.updating else 'create', target=context.task,
                      task=task, source=source, title=title, description='\n\n'.join(details))
    preview.draft()
    return preview


def association(preview):
    return preview.source.model_dump(exclude={'digest'}) | {'related_issues': []}


def save_draft(db, context: Scope, preview: Preview) -> Saved:
    if approved_task(db, context) != preview.task or lookup_source(db, context, preview.task) != preview.source:
        raise HTTPException(409, 'The task or source changed after preview. Start a new run from current context.')
    persist_draft(db, context.collection, context.meeting, context.task, preview.draft(), association(preview))
    return Saved(draft_id=context.task, meeting=context.meeting, transcript_version=context.transcript_version,
                 preview=preview)


def verify_draft(db, context: Scope, result: Saved) -> Saved:
    row = db.execute("""SELECT f.draft,f.association FROM meeting_findings f JOIN meetings m ON m.id=f.meeting
        WHERE m.collection_id=? AND m.id=? AND f.id=? AND f.version=?""",
                     (context.collection, result.meeting, result.draft_id, result.transcript_version)).fetchone()
    preview = result.preview
    if not row or row['draft'] != preview.draft().text or json.loads(row['association'] or 'null') != association(preview):
        raise HTTPException(409, 'The draft write was recorded, but read-back verification failed. Inspect it in MeetingFlow.')
    return result


@dataclass(frozen=True)
class Tool:
    id: str
    description: str
    output: type[StrictModel]
    depends_on: tuple[int, ...]
    handler: Callable
    arguments: type[Scope] = Scope
    approval_required: bool = False
    limit_ms: int = 5000


TOOLS = (
    Tool('meeting.get_approved_task', 'Check current meeting approval and transcript evidence', Task, (), approved_task),
    Tool('repository.lookup_source', 'Locate evidence in the selected snapshot', Source, (1,), lookup_source),
    Tool('draft.prepare', 'Prepare the exact local draft preview', Preview, (1, 2), prepare_draft),
    Tool('draft.save', 'Save the confirmed draft locally', Saved, (3,), save_draft, approval_required=True),
    Tool('draft.verify', 'Read the saved draft back and verify its fields', Saved, (4,), verify_draft),
)


def build_plan(run_id, context):
    return Plan(run_id=run_id, steps=[
        Step(step_id=index, tool=tool.id, arguments=context, depends_on=list(tool.depends_on),
             result_type=tool.output.__name__)
        for index, tool in enumerate(TOOLS, 1)
    ])


def validate_plan(plan, run_id, context):
    if plan != build_plan(run_id, context).model_copy(update={'revision': plan.revision}):
        raise HTTPException(422, 'The plan differs from the permitted tool order, arguments or scope.')


def invoke(db, step, outputs, approved=False):
    if not 1 <= step.step_id <= len(TOOLS) or TOOLS[step.step_id - 1].id != step.tool:
        raise HTTPException(422, 'Tool is outside the allowed registry.')
    tool = TOOLS[step.step_id - 1]
    if tool.approval_required and not approved:
        raise HTTPException(409, 'This tool requires exact draft confirmation.')
    return tool.output.model_validate(tool.handler(
        db, tool.arguments.model_validate(step.arguments), *(outputs[key] for key in tool.depends_on)))
