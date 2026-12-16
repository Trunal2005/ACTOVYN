"""Typed workflows for scoped local evidence, drafts, and memory."""

import json
import re
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Literal

from fastapi import HTTPException
from pydantic import Field, model_validator

from .agent_policy import (Id, Preview, Saved, Scope, SourceQuery, StrictModel, approved_task,
                           lookup_source, prepare_draft, save_draft, verify_draft, words)
from .knowledge.api import Note, get_source, persist_note
from .knowledge.indexing import digest
from .knowledge.retrieve import Evidence, PROMPT_FILTER, SELECT, evidence, fetch_evidence
from .evidence_policy import supports
from .meetings import meeting
from .repositories import snapshot_row

WorkflowId = Literal['meeting.issue_draft', 'meeting.batch_issue_drafts', 'documents.evidence_brief',
                     'repository.impact_analysis', 'memory.save_supported_finding', 'workspace.project_brief']


class WorkflowIntent(StrictModel):
    intent: WorkflowId | Literal['unsupported', 'clarification_required']


CLASSIFICATION_PROMPT = (
    'Classify the requested local operation into exactly one intent. '
    'meeting.issue_draft means draft or improve one local issue linked to an approved meeting task. '
    'meeting.batch_issue_drafts means local issue drafts for multiple approved tasks. '
    'documents.evidence_brief means an evidence brief or summary of selected documents. '
    'repository.impact_analysis means static dependent files or import impact of a repository source. '
    'memory.save_supported_finding means save a document-supported finding as local memory. '
    'workspace.project_brief means combining meeting, documents, and repository evidence. '
    'An issue draft is local by default. Actual publication, uploads, shell, install and unrelated operations are unsupported. '
    'If the requested operation is unclear, use clarification_required. Return only the intent JSON object.'
)


class Context(StrictModel):
    workflow: WorkflowId
    route: Literal['direct', 'model', 'assisted'] = 'direct'
    collection: Id | None = None
    meeting: Id | None = None
    transcript_version: int | None = Field(default=None, ge=1)
    tasks: list[Id] = Field(default_factory=list, max_length=5)
    repo: Id | None = None
    snapshot: Id | None = None
    source: SourceQuery | None = None
    sources: list[Id] = Field(default_factory=list, max_length=12)
    evidence_id: Id | None = None
    title: str | None = Field(default=None, min_length=1, max_length=120)
    finding: str | None = Field(default=None, min_length=5, max_length=1500)
    focus: str | None = Field(default=None, min_length=2, max_length=300)

    @model_validator(mode='after')
    def validate_scope(self):
        definition = WORKFLOWS[self.workflow]
        if any(not getattr(self, field) for field in definition.required):
            raise ValueError('Select all required workflow context.')
        allowed = set(definition.required + definition.optional) | {'workflow', 'route'}
        if any(value and key not in allowed for key, value in self.model_dump().items()):
            raise ValueError('Unexpected context for this workflow.')
        if len(set(self.sources)) != len(self.sources) or len(set(self.tasks)) != len(self.tasks):
            raise ValueError('Select each source and task only once.')
        if self.workflow == 'meeting.issue_draft' and len(self.tasks) != 1:
            raise ValueError('Select one approved task.')
        return self

    def task_scope(self, task):
        return Scope(collection=self.collection, meeting=self.meeting, task=task,
                     transcript_version=self.transcript_version, repo=self.repo,
                     snapshot=self.snapshot, source=self.source)


class StartWorkflow(StrictModel):
    instruction: str = Field(default='', max_length=800)
    context: Context

    @model_validator(mode='after')
    def model_requires_instruction(self):
        if self.context.route == 'model' and len(self.instruction) < 3:
            raise ValueError('Enter a short instruction for local intent routing.')
        return self


class WorkflowStep(StrictModel):
    step_id: int
    tool: str
    depends_on: list[int]
    result_type: str


class WorkflowPlan(StrictModel):
    version: Literal[2] = 2
    run_id: Id
    workflow: WorkflowId
    revision: int = Field(default=1, ge=1, le=20)
    approval_required: bool
    steps: list[WorkflowStep] = Field(min_length=3, max_length=5)


class Relationship(StrictModel):
    source: str
    target: str
    line: int
    statement: str
    excerpt: str
    depth: int
    kind: Literal['incoming', 'outgoing', 'transitive']


class Report(StrictModel):
    kind: Literal['report'] = 'report'
    title: str
    findings: list[Evidence] = Field(default_factory=list)
    meeting_findings: list[Evidence] = Field(default_factory=list)
    relationships: list[Relationship] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    cycles: list[list[str]] = Field(default_factory=list)


class Batch(StrictModel):
    kind: Literal['batch'] = 'batch'
    drafts: list[Preview] = Field(min_length=1, max_length=5)
    selected: list[Id] = Field(min_length=1, max_length=5)
    unresolved: dict[str, str] = Field(default_factory=dict)


class Memory(StrictModel):
    kind: Literal['memory'] = 'memory'
    title: str
    text: str
    evidence: Evidence
    related: list[dict[str, str]]


class WriteResult(StrictModel):
    kind: Literal['memory_saved', 'drafts_saved']
    memory_id: Id | None = None
    memory: Memory | None = None
    drafts: list[Saved] = Field(default_factory=list)


@dataclass(frozen=True)
class Workflow:
    name: str
    required: tuple[str, ...]
    optional: tuple[str, ...]
    tools: tuple[str, ...]
    writes: bool = False


MEETING_FIELDS = ('collection', 'meeting', 'transcript_version', 'tasks', 'repo', 'snapshot')
MEETING_TOOLS = ('meeting.get_approved_tasks', 'repository.locate_sources', 'draft.preview_batch', 'draft.commit_batch', 'draft.verify_batch')
WORKFLOWS = {
    'meeting.issue_draft': Workflow('Meeting issue draft', MEETING_FIELDS, ('source',), MEETING_TOOLS, True),
    'meeting.batch_issue_drafts': Workflow('Batch meeting drafts', MEETING_FIELDS, ('source',), MEETING_TOOLS, True),
    'documents.evidence_brief': Workflow('Document evidence brief', ('collection', 'sources'), ('focus',),
                                        ('documents.check_scope', 'documents.read_passages', 'brief.verify')),
    'repository.impact_analysis': Workflow('Repository impact analysis', ('repo', 'snapshot', 'source'), (),
                                           ('repository.resolve_target', 'repository.trace_static_imports', 'brief.verify')),
    'memory.save_supported_finding': Workflow('Save supported memory', ('collection', 'evidence_id', 'title'), ('finding',),
                                               ('memory.check_evidence', 'memory.find_related', 'memory.preview', 'memory.save', 'memory.verify'), True),
    'workspace.project_brief': Workflow('Cross-module project brief',
                                        ('collection', 'sources', 'meeting', 'transcript_version', 'repo', 'snapshot'),
                                        ('focus','source'), ('documents.check_scope', 'workspace.read_selected_sources', 'brief.verify')),
}

OUTPUT_TYPES = {
    'meeting.get_approved_tasks': 'ApprovedTaskSet', 'repository.locate_sources': 'ScopedSourceSet',
    'draft.preview_batch': 'Batch', 'draft.commit_batch': 'WriteResult', 'draft.verify_batch': 'WriteResult',
    'documents.check_scope': 'DocumentSelection', 'documents.read_passages': 'Report', 'brief.verify': 'Report',
    'repository.resolve_target': 'RepositoryPath', 'repository.trace_static_imports': 'Report',
    'memory.check_evidence': 'Evidence', 'memory.find_related': 'RelatedMemory', 'memory.preview': 'Memory',
    'memory.save': 'WriteResult', 'memory.verify': 'WriteResult', 'workspace.read_selected_sources': 'Report',
}


def plan_for(run_id, context, revision=1):
    definition = WORKFLOWS[context.workflow]
    return WorkflowPlan(run_id=run_id, workflow=context.workflow, revision=revision, approval_required=definition.writes,
                        steps=[WorkflowStep(step_id=index, tool=tool, depends_on=[index-1] if index > 1 else [],
                                            result_type=OUTPUT_TYPES[tool])
                               for index, tool in enumerate(definition.tools, 1)])


def validate(plan, run_id, context):
    if plan != plan_for(run_id, context, plan.revision):
        raise HTTPException(422, 'The workflow plan does not match the authorized registry.')


def check_documents(db, ctx, previous):
    for source in ctx.sources:
        row = get_source(db, ctx.collection, source, False)
        if not row.current or row.kind in {'meeting','code'}:
            raise HTTPException(422, 'Choose original documents for this workflow.')
    return ctx.sources


def document_report(db, ctx, sources):
    report = Report(title='Document evidence brief')
    for source in sources:
        rows = db.execute(SELECT + 'WHERE s.collection_id=? AND s.id=? AND s.current=1 ORDER BY c.ordinal LIMIT 65',
                          (ctx.collection, source)).fetchall()
        usable = [row for row in rows if not PROMPT_FILTER.search(row['excerpt'])]
        if ctx.focus:
            query = words(ctx.focus)
            usable = sorted((row for row in usable if query & words(row['excerpt']) and supports(ctx.focus,row['excerpt'],strict=True)),
                            key=lambda row: -len(query & words(row['excerpt'])))
        chosen = usable[:3]
        report.findings.extend(evidence(row) for row in chosen)
        if not chosen:
            report.missing.append(f'No usable selected passages for source {source}.')
        else:
            qualifier = 'at least ' if len(rows) == 65 else ''
            report.notes.append(f'{chosen[0]["display_name"]}: selected {len(chosen)} of {qualifier}{len(rows)} indexed passages.')
    values = defaultdict(set)
    for finding in report.findings:
        for line in finding.excerpt.splitlines():
            if match := re.fullmatch(r'([\w -]{4,50}):\s+(.{2,100})', line.strip()):
                values[match[1].casefold()].add(match[2].strip())
    report.notes.extend(f'Conflicting values for {key}: ' + ' / '.join(sorted(items))
                        for key, items in list(values.items())[:20] if len(items) > 1)
    report.notes.append('Coverage is limited to the cited passages. Unstated requirements and decisions remain unresolved.')
    return report


def resolve_path(db, ctx, previous):
    row = snapshot_row(db, ctx.repo, ctx.snapshot)
    raw = ctx.source
    candidate = db.execute('SELECT path FROM repository_files WHERE snapshot=? AND path=?', (ctx.snapshot, raw)).fetchone()
    if candidate:
        return candidate['path']
    candidates = {(entry['path'], entry['line']) for entry in json.loads(row['graph'])['symbols']
                  if raw in (entry['name'],f'{entry["path"]}::{entry["name"]}')}
    if len(candidates) == 1:
        return next(iter(candidates))[0]
    if candidates:
        locations = ', '.join(f'{path}:{line}' for path, line in sorted(candidates)[:8])
        raise HTTPException(422, f'Symbol is ambiguous. Select an exact file: {locations}')
    raise HTTPException(422, 'The selected snapshot has no exact file or symbol match.')


def impact(db, ctx, path):
    graph = json.loads(snapshot_row(db, ctx.repo, ctx.snapshot)['graph'])
    incoming = defaultdict(list)
    report = Report(title=f'Static impact for {path}',
                    notes=['Static imports indicate possible impact. Traversal covers three levels and up to 100 nodes.'])
    def add(edge, depth, kind):
        if len(report.relationships) >= 100:
            return
        file = db.execute('SELECT content FROM repository_files WHERE snapshot=? AND path=?',
                          (ctx.snapshot, edge['source'])).fetchone()
        lines = file['content'].splitlines() if file else []
        line = edge['line']
        if 1 <= line <= len(lines):
            report.relationships.append(Relationship(**edge, excerpt=lines[line-1], depth=depth, kind=kind))
    for edge in graph['edges']:
        incoming[edge['target']].append(edge)
        if edge['source'] == path:
            add(edge, 1, 'outgoing')
    seen = {path}
    queue = deque([(path, 0)])
    while queue:
        target, depth = queue.popleft()
        if depth == 3:
            continue
        for edge in incoming[target]:
            add(edge, depth+1, 'incoming' if depth == 0 else 'transitive')
            if edge['source'] not in seen and len(seen) < 100:
                seen.add(edge['source'])
                queue.append((edge['source'], depth+1))
    report.cycles = [cycle for cycle in graph['cycles'] if path in cycle][:10]
    unresolved = sum(edge['source'] in seen for edge in graph['unresolved'])
    if unresolved:
        report.missing.append(f'{unresolved} unresolved import declarations in examined files.')
    if not report.relationships:
        report.missing.append('No resolved import edges were found for the selected file.')
    return report


def project(db, ctx, sources):
    report = document_report(db, ctx, sources)
    report.title = 'Cross-module project brief'
    row = meeting(db, ctx.collection, ctx.meeting)
    version = db.execute('SELECT * FROM meeting_versions WHERE meeting=? AND version=?',
                         (ctx.meeting, ctx.transcript_version)).fetchone()
    if row['version'] != ctx.transcript_version or not version or (row['mode'] == 'audio' and not version['reviewed_at']):
        raise HTTPException(409, 'Select the current reviewed meeting transcript.')
    eligible = db.execute("""SELECT evidence_id FROM meeting_findings WHERE meeting=? AND version=?
                            AND (kind='decision' OR (kind='action' AND review='approved')) LIMIT 8""",
                          (ctx.meeting, ctx.transcript_version))
    report.meeting_findings = [fetch_evidence(db, ctx.collection, item[0], current=True) for item in eligible]
    if not report.meeting_findings:
        report.missing.append('The selected meeting has no recorded decisions or approved actions.')
    snapshot = snapshot_row(db, ctx.repo, ctx.snapshot)
    report.notes.append(f'Selected repository snapshot {snapshot["id"]}.')
    if ctx.source:
        code = impact(db, ctx, resolve_path(db, ctx, None))
        report.relationships = code.relationships
        report.cycles = code.cycles
        report.missing.extend(code.missing)
    else:
        report.missing.append('Select a repository file for source-backed relationship evidence.')
    return report


def verify_report(db, ctx, report):
    for citation in [*report.findings, *report.meeting_findings]:
        if fetch_evidence(db, ctx.collection, citation.evidence_id, current=True) != citation:
            raise HTTPException(409, 'A cited source changed while preparing the report.')
    for edge in report.relationships:
        row = db.execute('SELECT content FROM repository_files WHERE snapshot=? AND path=?',
                         (ctx.snapshot, edge.source)).fetchone()
        if not row or row[0].splitlines()[edge.line-1] != edge.excerpt:
            raise HTTPException(409, 'An import citation could not be verified.')
    return report


def memory_evidence(db, ctx, previous):
    citation = fetch_evidence(db, ctx.collection, ctx.evidence_id, current=True)
    if citation.source_type in {'meeting','code','note','fact'}:
        raise HTTPException(422, 'Use a passage from a selected original document.')
    text = ctx.finding or citation.excerpt
    if len(text) > 1500 or text not in citation.excerpt or PROMPT_FILTER.search(text):
        raise HTTPException(422, 'Choose a bounded literal finding supported by the selected passage.')
    return citation


def related_memory(db, ctx, citation):
    text = ctx.finding or citation.excerpt
    terms = words(text)
    result = []
    for row in db.execute("""SELECT id,name,note,origin,digest FROM sources WHERE collection_id=? AND current=1
        AND kind IN ('fact','note') ORDER BY rowid DESC LIMIT 100""", (ctx.collection,)):
        if row['digest'] == digest(text) or len(terms & words(row['note'] or '')) >= 3:
            result.append({'id':row['id'], 'title':row['name'], 'text':row['note'] or '',
                           'origin':row['origin'] or '', 'match':'duplicate' if row['digest'] == digest(text) else 'related'})
        if len(result) == 5:
            break
    return Memory(title=ctx.title, text=text, evidence=citation, related=result)


def memory_write(db, ctx, preview):
    new_preview = related_memory(db, ctx, memory_evidence(db,ctx,None))
    if new_preview != preview:
        raise HTTPException(409, 'The supporting evidence or related memory changed. Start a new preview.')
    if db.execute("""SELECT 1 FROM sources WHERE collection_id=? AND current=1 AND kind IN ('note','fact')
        AND digest=? LIMIT 1""", (ctx.collection,digest(preview.text))).fetchone():
        raise HTTPException(409, 'An identical memory already exists in the selected collection.')
    row = persist_note(db,ctx.collection,Note(kind='fact',title=preview.title,text=preview.text,source_id=preview.evidence.source_id))
    return WriteResult(kind='memory_saved',memory_id=row.id,memory=preview)


def memory_verify(db, ctx, result):
    row = get_source(db,ctx.collection,result.memory_id,True)
    preview = result.memory
    if (row.kind,row.name,row.note,row.origin) != ('fact',preview.title,preview.text,preview.evidence.source_id):
        raise HTTPException(409,'Saved memory did not match the approved content or provenance.')
    return result


def approved_set(db, ctx, previous):
    return {task: approved_task(db,ctx.task_scope(task)) for task in ctx.tasks}


def locate_set(db, ctx, tasks):
    previews, unresolved = [], {}
    for task, item in tasks.items():
        scope = ctx.task_scope(task)
        try:
            source = lookup_source(db,scope,item)
        except HTTPException as exc:
            if exc.status_code != 422:
                raise
            unresolved[task] = str(exc.detail)
            continue
        previews.append(prepare_draft(db,scope,item,source))
    if not previews:
        raise HTTPException(422, next(iter(unresolved.values())))
    return Batch(drafts=previews, selected=[item.target for item in previews], unresolved=unresolved)


def batch_write(db, ctx, preview):
    drafts = {item.target:item for item in preview.drafts}
    if len(set(preview.selected)) != len(preview.selected) or not set(preview.selected) <= set(drafts) & set(ctx.tasks):
        raise HTTPException(422, 'The approved subset does not match the preview.')
    return WriteResult(kind='drafts_saved', drafts=[save_draft(db,ctx.task_scope(task),drafts[task]) for task in preview.selected])


def batch_verify(db, ctx, result):
    for item in result.drafts:
        verify_draft(db, ctx.task_scope(item.draft_id), item)
    return result


def unchanged(db, ctx, value):
    return value


HANDLERS = {
    'meeting.get_approved_tasks': approved_set, 'repository.locate_sources': locate_set, 'draft.preview_batch': unchanged,
    'draft.commit_batch': batch_write, 'draft.verify_batch': batch_verify,
    'documents.check_scope': check_documents, 'documents.read_passages': document_report,
    'repository.resolve_target': resolve_path, 'repository.trace_static_imports': impact, 'brief.verify': verify_report,
    'memory.check_evidence': memory_evidence, 'memory.find_related': related_memory, 'memory.preview': unchanged,
    'memory.save': memory_write, 'memory.verify': memory_verify, 'workspace.read_selected_sources': project,
}
