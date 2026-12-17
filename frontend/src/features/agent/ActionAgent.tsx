import { useEffect, useRef, useState } from 'react'
import { ArrowLeft } from 'lucide-react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { jsonRequest, knowledge, scoped, formatLocation, type Collection, type Evidence, type Source as DocumentSource } from '../knowledge/client'
import { activeStatuses, agent, mergeEvents, mutate, statusLabel, type AgentEvent, type Batch, type Diagnostics, type Run, type Source, type Summary, type Report } from './client'
import type { LocalIntentPrediction } from './ModelLab'
import '../knowledge/knowledge.css'
import '../knowledge/meeting.css'
import './agent.css'

type Meeting = { id: string; title: string; version: number; mode: string }
type MeetingDetail = Meeting & {
  reviewed_at: string | null; findings: { id: string; kind: string; title: string; review: string }[]
}
type Repo = { id: string; name: string }
type Snapshot = { id: string; created_at: string; commit_sha: string | null }
type Hint = { outcome:string; reason:string; workflow:string | null; candidates:string[]; missing?:string[]; shadow?:LocalIntentPrediction|null }
type Suggestion = { id:string; kind:string; title:string; reason:string; parent:string | null }

const toolNames: Record<string, string> = {
  'meeting.get_approved_task': 'Check approved meeting task',
  'repository.lookup_source': 'Locate repository evidence',
  'draft.prepare': 'Prepare local draft preview',
  'draft.save': 'Save approved local draft',
  'draft.verify': 'Verify the stored draft',
}

const issue = 'meeting.issue_draft'
const batch = 'meeting.batch_issue_drafts'
const documents = 'documents.evidence_brief'
const impact = 'repository.impact_analysis'
const memory = 'memory.save_supported_finding'
const project = 'workspace.project_brief'

function Citation({ item }: { item: Evidence }) {
  return <details className="agent-capability">
    <summary>{item.display_name} · {formatLocation(item.location)}</summary>
    <blockquote className="meeting-source">{item.excerpt}</blockquote>
  </details>
}

function ReportPanel({ result, repo, snapshot }: { result: Report; repo?:string; snapshot?:string }) {
  const [copied,setCopied] = useState(false)
  const markdown = [
    `# ${result.title}`, ...result.notes, ...result.missing.map((item) => `Missing: ${item}`),
    ...[...result.findings,...result.meeting_findings].map((item) => `## ${item.display_name} · ${formatLocation(item.location)}\n${item.excerpt}`),
    ...result.relationships.map((edge) => `- ${edge.kind}: ${edge.source}:${edge.line} → ${edge.target} · ${edge.excerpt}`),
  ].join('\n\n')
  function download() {
    const url = URL.createObjectURL(new Blob([markdown], {type:'text/markdown'}))
    const link = document.createElement('a')
    link.href = url; link.download = 'actovyn-evidence-brief.md'; link.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  return <section className="agent-preview" aria-label="Verified evidence report">
    <h3>{result.title}</h3>
    <div className="agent-controls"><button className="button button-outline" onClick={download}>Export Markdown</button>
      <button className="button button-outline" onClick={() => { void navigator.clipboard.writeText(markdown).then(() => setCopied(true)) }}>
        {copied ? 'Copied' : 'Copy Markdown'}
      </button></div>
    {result.notes.map((note) => <p key={note}>{note}</p>)}
    {result.missing.length > 0 && <div><h4>Missing or unresolved</h4><ul>{result.missing.map((note) => <li key={note}>{note}</li>)}</ul></div>}
    {result.findings.length > 0 && <section><h4>Document evidence</h4>{result.findings.map((item) => <Citation key={item.evidence_id} item={item} />)}</section>}
    {result.meeting_findings.length > 0 && <section><h4>Meeting evidence</h4>{result.meeting_findings.map((item) => <Citation key={item.evidence_id} item={item} />)}</section>}
    {result.relationships.length > 0 && <section><h4>Repository relationships</h4>
      <Link to={`/workspace/architecture?${new URLSearchParams({repo:repo ?? '',snapshot:snapshot ?? ''})}`}>Open Architecture Analyzer</Link>
      {result.relationships.map((edge,index) => <details className="agent-capability" key={index}>
        <summary>{edge.kind} · {edge.source}:{edge.line} → {edge.target}</summary>
        <pre className="meeting-source">{edge.excerpt}</pre>
      </details>)}
      {result.cycles.map((cycle) => <p key={cycle.join(',')}>Import cycle · {cycle.join(', ')}</p>)}</section>}
  </section>
}

function SelectedSource({ source }: { source: Source }) {
  const [excerpt, setExcerpt] = useState('')
  const [error, setError] = useState('')
  async function open() {
    const query = new URLSearchParams({ path: source.path })
    try {
      const file = await knowledge<{ content: string; digest: string }>(`repositories/${source.repo}/${source.snapshot}/source?${query}`)
      if (file.digest !== source.digest) throw new Error('The stored file does not match the cited digest.')
      const start = Math.max(0, source.line - 3)
      setExcerpt(file.content.split('\n').slice(start, start + 8)
        .map((line, offset) => `${start + offset + 1}  ${line}`).join('\n'))
    } catch (failure) { setError((failure as Error).message) }
  }
  return <>
    <p><strong>Source</strong> {source.path}:{source.line} {source.symbol && <code>{source.symbol}</code>}</p>
    <button className="button button-outline" type="button" onClick={() => void open()}>Inspect source evidence</button>
    {excerpt && <pre aria-label="Cited source" className="meeting-source">{excerpt}</pre>}
    {error && <p role="alert">{error}</p>}
  </>
}

export function ActionAgent() {
  const [params, setParams] = useSearchParams()
  const { state } = useLocation()
  const id = params.get('run') ?? ''
  const template = params.get('template') ?? ''
  const templateRevision = Number(params.get('revision'))
  const replayRequest = useRef<{signature:string;id:string} | null>(null)
  const [instruction, setInstruction] = useState(typeof state?.instruction === 'string' ? state.instruction.slice(0, 800) : '')
  const [workflow,setWorkflow] = useState(params.get('workflow') ?? issue)
  const [route,setRoute] = useState<'model'|'direct'|'assisted'>(params.has('workflow') ? 'direct' : 'model')
  const [shadow,setShadow] = useState(false)
  const [shadowRelease,setShadowRelease] = useState<'v1'|'v2'>('v1')
  const [collections, setCollections] = useState<Collection[]>([])
  const [collection, setCollection] = useState('personal')
  const [meetings, setMeetings] = useState<Meeting[]>([])
  const [meeting, setMeeting] = useState('')
  const [detail, setDetail] = useState<MeetingDetail | null>(null)
  const [task, setTask] = useState('')
  const [repos, setRepos] = useState<Repo[]>([])
  const [repo, setRepo] = useState('')
  const [snapshots, setSnapshots] = useState<Snapshot[]>([])
  const [snapshot, setSnapshot] = useState('')
  const [source, setSource] = useState('')
  const [graph,setGraph] = useState<{files:{path:string;digest:string}[];symbols:{path:string;name:string;line:number}[]} | null>(null)
  const [selectedTasks,setSelectedTasks] = useState<string[]>([])
  const [availableDocs,setAvailableDocs] = useState<DocumentSource[]>([])
  const [selectedDocs,setSelectedDocs] = useState<string[]>([])
  const [search,setSearch] = useState('')
  const [citations,setCitations] = useState<Evidence[]>([])
  const [citation,setCitation] = useState('')
  const [memoryTitle,setMemoryTitle] = useState('')
  const [memorySource,setMemorySource] = useState('')
  const [options,setOptions] = useState<Diagnostics['workflows']>([])
  const [hint,setHint] = useState<Hint | null>(null)
  const [suggestions,setSuggestions] = useState<Suggestion[]>([])
  const suggestionTask = useRef('')
  const [history, setHistory] = useState<Summary[]>([])
  const [historyFilter,setHistoryFilter] = useState('')
  const [discovering,setDiscovering] = useState(false)
  const instructionRevision = useRef(0)
  const [run, setRun] = useState<Run | null>(null)
  const [events, setEvents] = useState<AgentEvent[]>([])
  const [editing, setEditing] = useState<{ title: string; description: string; target?:string } | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    instructionRevision.current++
    setDiscovering(false)
    setHint(null)
    setSuggestions([])
  },[collection,repo,snapshot])

  useEffect(() => {
    const abort = new AbortController()
    const options = { signal: abort.signal }
    const report = (failure: Error) => { if (!abort.signal.aborted) setError(failure.message) }
    void knowledge<Collection[]>('collections', options).then(setCollections, report)
    void knowledge<Repo[]>('repositories', options).then(setRepos, report)
    void agent<Summary[]>('runs', abort.signal).then(setHistory, report)
    void agent<Diagnostics>('diagnostics',abort.signal).then((data) => setOptions(data.workflows),report)
    return () => abort.abort()
  }, [])

  useEffect(() => {
    const abort = new AbortController()
    setMeetings([]); setMeeting('')
    setAvailableDocs([]); setSelectedDocs([]); setCitations([]); setCitation(''); setMemorySource('')
    void knowledge<Meeting[]>(scoped('meetings', collection), { signal: abort.signal }).then(setMeetings,
      (failure: Error) => { if (!abort.signal.aborted) setError(failure.message) })
    void knowledge<DocumentSource[]>(scoped('documents',collection),{signal:abort.signal}).then(setAvailableDocs,
      (failure: Error) => { if (!abort.signal.aborted) setError(failure.message) })
    return () => abort.abort()
  }, [collection])

  useEffect(() => {
    const abort = new AbortController()
    setDetail(null); setTask(''); setSelectedTasks([])
    if (meeting) void knowledge<MeetingDetail>(scoped(`meetings/${meeting}`, collection), { signal: abort.signal })
      .then(setDetail, (failure: Error) => { if (!abort.signal.aborted) setError(failure.message) })
    return () => abort.abort()
  }, [collection, meeting])

  useEffect(() => {
    if (detail?.findings.some((item) => item.id===suggestionTask.current && item.review==='approved')) {
      setTask(suggestionTask.current); suggestionTask.current=''
    }
  },[detail])

  useEffect(() => {
    const abort = new AbortController()
    setSnapshots([]); setSnapshot('')
    if (repo) void knowledge<Snapshot[]>(`repositories/${repo}/snapshots`, { signal: abort.signal }).then(setSnapshots,
      (failure: Error) => { if (!abort.signal.aborted) setError(failure.message) })
    return () => abort.abort()
  }, [repo])

  useEffect(() => {
    const abort = new AbortController()
    setGraph(null)
    if (repo && snapshot) void knowledge<NonNullable<typeof graph>>(`repositories/${repo}/${snapshot}/graph`,{signal:abort.signal})
      .then(setGraph,() => {})
    return () => abort.abort()
  },[repo,snapshot])

  useEffect(() => {
    setRun(null); setEvents([]); setEditing(null)
    if (!id) return
    const abort = new AbortController()
    let next: number
    let after = 0
    async function refresh() {
      let delay = 650
      try {
        const endpoint = `runs/${encodeURIComponent(id)}`
        const [current, incoming] = await Promise.all([
          agent<Run>(endpoint, abort.signal),
          agent<AgentEvent[]>(`${endpoint}/events?after=${after}`, abort.signal),
        ])
        if (abort.signal.aborted) return
        setRun(current)
        if (incoming.length) {
          after = Math.max(after,...incoming.map((event) => event.seq))
          setEvents((previous) => mergeEvents(previous,incoming))
        }
        setHistory((previous) => [current, ...previous.filter((item) => item.id !== id)].slice(0, 30))
        if (!activeStatuses.has(current.status)) delay = 1700
      } catch (failure) {
        if (!abort.signal.aborted) setError((failure as Error).message)
        delay = 2600
      } finally {
        if (!abort.signal.aborted) next = window.setTimeout(refresh, delay)
      }
    }
    void refresh()
    return () => { abort.abort(); clearTimeout(next) }
  }, [id])

  async function act(command: () => Promise<Run>) {
    setBusy(true); setError('')
    try {
      const current = await command()
      if (current.id !== id) setParams({ run: current.id })
      else setRun(current)
      setEditing(null)
    } catch (failure) { setError((failure as Error).message) }
    finally { setBusy(false) }
  }

  const eligible = detail && (detail.mode !== 'audio' || detail.reviewed_at)
    ? detail.findings.filter((item) => item.kind === 'action' && item.review === 'approved') : []
  const preview = run?.preview && !('kind' in run.preview) ? run.preview : null
  const batchPreview = run?.preview?.hasOwnProperty('drafts') ? run.preview as Batch : null
  const memoryPreview = run?.preview && 'kind' in run.preview && run.preview.kind === 'memory' ? run.preview : null
  const savedDrafts = run?.result && 'kind' in run.result && run.result.kind === 'drafts_saved'
  const report = run?.result && 'kind' in run.result && run.result.kind === 'report' ? run.result : null
  const writes = run?.result && 'kind' in run.result && run.result.kind !== 'report' ? run.result : null
  const awaiting = run?.status === 'awaiting_approval'
  const canCancel = run && ['created', 'planning', 'validating', 'running', 'awaiting_approval'].includes(run.status)
  const confirm = { payload_hash: run?.payload_hash }
  const meetingLink = run ? `/workspace/meeting-flow?${new URLSearchParams({
    collection: run.context.collection ?? '', meeting: run.context.meeting ?? '',
  })}` : '/workspace/meeting-flow'
  const useMeeting = [issue,batch,project].includes(workflow)
  const useRepository = [issue,batch,project,impact].includes(workflow)
  const useDocuments = [documents,project].includes(workflow)
  const candidates = graph?.symbols.filter((item) => item.name.toLowerCase() === source.trim().toLowerCase()) ?? []
  const legacy = workflow === issue && route === 'model'
  const invalid = (route !== 'direct' && instruction.trim().length < 3) ||
    (route === 'assisted' && ![documents,impact,project].includes(workflow)) ||
    (useMeeting && !detail?.version) || (useRepository && !snapshot) ||
    (workflow === issue && !task) || (workflow === batch && !selectedTasks.length) ||
    (useDocuments && !selectedDocs.length) || (workflow === impact && !source.trim()) ||
    (workflow === memory && (!citation || !memoryTitle.trim())) || (useRepository && candidates.length > 1)

  function runWorkflow() {
    const context = {
      ...(legacy ? {collection,meeting,task,transcript_version:detail?.version,repo,snapshot,source:source.trim() || null} : {
        workflow,route,
        ...([issue,batch,project,documents,memory].includes(workflow) ? {collection} : {}),
        ...(useMeeting ? {meeting,transcript_version:detail?.version} : {}),
        ...(workflow === issue ? {tasks:[task]} : workflow === batch ? {tasks:selectedTasks} : {}),
        ...(useRepository ? {repo,snapshot,source:source.trim() || null} : {}),
        ...(useDocuments ? {sources:selectedDocs,focus:search.trim() || null} : {}),
        ...(workflow === memory ? {evidence_id:citation,title:memoryTitle} : {}),
      }),
    }
    if (template) {
      const signature=JSON.stringify({template,templateRevision,context})
      if (replayRequest.current?.signature!==signature) replayRequest.current={signature,id:crypto.randomUUID()}
      const request=jsonRequest('POST',{revision:templateRevision,request_id:replayRequest.current.id,context})
      void act(() => knowledge<Run>(`templates/${encodeURIComponent(template)}/replay`,{
        ...request,headers:{...request.headers,'X-Actovyn-Agent':'1'},
      }))
    } else {
      void act(() => mutate<Run>(route==='assisted' ? 'assisted-runs' : 'runs',{instruction,context}))
    }
  }

  async function findEvidence() {
    setError(''); setCitation('')
    try {
      const response = await knowledge<{evidence:Evidence[]}>('knowledge/search',jsonRequest('POST',{
        collection_id:collection,query:search,strategy:'keyword',limit:8,source_ids:[memorySource],
      }))
      setCitations(response.evidence)
    } catch (failure) { setError((failure as Error).message) }
  }

  async function discover() {
    const revision = ++instructionRevision.current
    setError(''); setHint(null); setSuggestions([]); setDiscovering(true)
    try {
      const text = instruction.trim()
      const fields = {
        collection,meeting,transcript_version:detail?.version,tasks:task || selectedTasks.length,
        repo,snapshot,source:source.trim(),sources:selectedDocs.length,evidence_id:citation,title:memoryTitle.trim(),
      }
      const [decision,matches] = await Promise.all([
        mutate<Hint>('route',{instruction:text,routing_mode:shadow ? 'shadow' : 'hybrid',shadow_release:shadowRelease,context_fields:Object.keys(fields).filter((key) => fields[key as keyof typeof fields])}),
        mutate<Suggestion[]>('context-suggestions',{instruction:text,collection,...(repo && snapshot ? {repo,snapshot} : {})}),
      ])
      if (revision!==instructionRevision.current) return
      setHint(decision); setSuggestions(matches)
      if (decision.workflow && ['supported','insufficient_context'].includes(decision.outcome)) setWorkflow(decision.workflow)
    } catch (failure) { if (revision===instructionRevision.current) setError((failure as Error).message) }
    finally { if (revision===instructionRevision.current) setDiscovering(false) }
  }

  function chooseSuggestion(item:Suggestion) {
    if (item.kind==='meeting') setMeeting(item.id)
    if (item.kind==='task' && item.parent) {
      if (meeting===item.parent) setTask(item.id)
      else { suggestionTask.current=item.id; setMeeting(item.parent) }
    }
    if (item.kind==='document') {
      if (workflow===memory) { setMemorySource(item.id); setCitation(''); setCitations([]) }
      else setSelectedDocs((existing) => [...new Set([...existing,item.id])].slice(0,12))
    }
    if (item.kind==='file' && item.parent===snapshot) setSource(item.id)
  }

  return <div className="module-page agent-page">
    <Link className="back-link" to="/workspace"><ArrowLeft size={15} /> Workspace overview</Link>
    <header className="page-heading" data-vyn-guide="action-agent">
      <h1>Action Agent</h1><p>Run scoped evidence workflows and confirm local changes before they are saved.</p>
    </header>
    <div className="agent-grid">
      <form className="workspace-surface knowledge-form agent-panel" data-vyn-reserved aria-label="Agent command"
        onSubmit={(event) => {
          event.preventDefault()
          runWorkflow()
        }}>
        <h2>{template ? 'Bind fresh workflow inputs' : 'Describe your task'}</h2>
        {template && <p className="response-meta">Teach Once revision {templateRevision}. Any write waits for a new approval.</p>}
        {route !== 'direct' && <label>Instruction<textarea aria-label="Instruction" required minLength={3} maxLength={800} value={instruction}
          onChange={(event) => { instructionRevision.current++; setDiscovering(false); setInstruction(event.target.value); setHint(null); setSuggestions([]) }}
          placeholder="Describe what you want to accomplish…" /></label>}
        {route==='model' && <div>
          <label><span><input type="checkbox" checked={shadow} disabled={discovering} onChange={(event) => {
            setShadow(event.target.checked); setHint(null)
          }} /> Compare local classifier in shadow mode</span></label>
          {shadow && <label>Shadow model version<select value={shadowRelease} disabled={discovering} onChange={(event)=>{
            setShadowRelease(event.target.value==='v2' ? 'v2' : 'v1'); setHint(null)
          }}><option value="v1">AIR v1</option><option value="v2">AIR v2</option></select></label>}
          <button type="button" className="button button-outline" disabled={discovering || instruction.trim().length<3}
            onClick={() => void discover()}>{discovering ? 'Finding a matching workflow…' : 'Find workflow and context'}</button>
          {hint && <div className="agent-advice" role="status" aria-label="Workflow suggestion"><p>{hint.reason}</p>
            {hint.shadow && <p>Shadow prediction · v{hint.shadow.version} · {hint.shadow.intent} · {(hint.shadow.confidence*100).toFixed(1)}% · {hint.shadow.abstained ? 'abstained' : 'advisory'}</p>}
            {hint.missing?.length ? <p>Required context · {hint.missing.map((item) => item.replaceAll('_',' ')).join(', ')}</p> : null}
            {hint.workflow && ['supported','insufficient_context'].includes(hint.outcome) && <button type="button" className="button button-outline" onClick={() => {
              setWorkflow(hint.workflow ?? issue); setRoute('direct')
            }}>Use {options.find((item) => item.id===hint.workflow)?.name ?? hint.workflow} directly</button>}
          </div>}
          {suggestions.length>0 && <ul className="agent-plan" aria-label="Scoped context suggestions">
            {suggestions.map((item) => <li key={`${item.kind}/${item.id}`}>
              <span>{item.title}{item.kind==='file' && item.title!==item.id ? ` · ${item.id}` : ''} <small>{item.kind} · {item.reason}</small></span>
              {item.kind!=='memory' && <button type="button" className="button button-outline"
                onClick={() => chooseSuggestion(item)}>Choose {item.kind}</button>}
            </li>)}
          </ul>}
        </div>}
        {route==='assisted' && <p className="agent-advice">Experimental read. Choose a workflow and its sources below. The server checks the instruction and scope before running.</p>}
        {!template && <details className="agent-advanced" open={route!=='model'}>
          <summary>Advanced configuration</summary>
        <div className="agent-fields"><label>Workflow<select aria-label="Workflow" value={workflow} onChange={(event) => setWorkflow(event.target.value)}>
          {options.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select></label><label>Execution route<select aria-label="Execution route" value={route}
          onChange={(event) => {
            const value=event.target.value
            setRoute(value==='direct' || value==='assisted' ? value : 'model')
            if (value==='assisted' && ![documents,impact,project].includes(workflow)) setWorkflow(documents)
          }}>
          <option value="direct">Choose workflow · direct</option><option value="model">Ask agent · local Qwen</option>
          <option value="assisted">Experimental · assisted read</option>
        </select></label></div>
        </details>}
        <h3 className="agent-context-title">Workspace context</h3>
        <div className="agent-fields">
          {workflow !== impact && <label>Knowledge collection<select aria-label="Knowledge collection" value={collection} onChange={(event) => setCollection(event.target.value)}>
            {collections.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </select></label>}
          {useMeeting && <label>Meeting<select aria-label="Meeting" value={meeting} onChange={(event) => setMeeting(event.target.value)}>
            <option value="">Select meeting</option>
            {meetings.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
          </select></label>}
          {workflow === issue && <label>Approved action<select aria-label="Approved action" value={task} onChange={(event) => setTask(event.target.value)}>
            <option value="">Select approved action</option>
            {eligible.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
          </select></label>}
          {workflow === batch && <label>Approved actions<select multiple size={4} aria-label="Approved actions" value={selectedTasks}
            onChange={(event) => setSelectedTasks(Array.from(event.target.selectedOptions,(item) => item.value).slice(0,5))}>
            {eligible.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
          </select></label>}
          {useRepository && <><label>Repository<select aria-label="Repository" value={repo} onChange={(event) => setRepo(event.target.value)}>
            <option value="">Select repository</option>
            {repos.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </select></label>
          <label>Snapshot<select aria-label="Snapshot" value={snapshot} onChange={(event) => setSnapshot(event.target.value)}>
            <option value="">Select repository version</option>
            {snapshots.map((item) => <option key={item.id} value={item.id}>
              {item.commit_sha?.slice(0, 8) ?? item.id.slice(5, 13)} · {item.created_at}
            </option>)}
          </select></label>
          <label>Exact file or symbol<input aria-label="Exact file or symbol" list="agent-snapshot-files" value={source} maxLength={180}
            onChange={(event) => setSource(event.target.value)} placeholder="invoice.py or send_invoice" /></label>
          <datalist id="agent-snapshot-files">{graph?.files.map((file) => <option key={file.path} value={file.path} />)}</datalist></>}
          {useDocuments && <label>Documents<select multiple size={4} aria-label="Documents" value={selectedDocs}
            onChange={(event) => setSelectedDocs(Array.from(event.target.selectedOptions,(item) => item.value).slice(0,12))}>
            {availableDocs.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </select></label>}
          {(useDocuments || workflow === memory) && <label>{workflow === memory ? 'Find supporting evidence' : 'Focus (optional)'}
            <input aria-label="Evidence search" maxLength={300} value={search} onChange={(event) => setSearch(event.target.value)} />
          </label>}
          {workflow === memory && <><label>Evidence document<select aria-label="Evidence document" value={memorySource} onChange={(event) => {
            setMemorySource(event.target.value); setCitation(''); setCitations([])
          }}>
            <option value="">Select document</option>{availableDocs.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </select></label><button type="button" className="button button-outline" disabled={!memorySource || search.trim().length<2}
            onClick={() => void findEvidence()}>Find evidence</button>
          <label>Supporting passage<select aria-label="Supporting passage" value={citation} onChange={(event) => setCitation(event.target.value)}>
            <option value="">Select evidence</option>{citations.map((item) => <option key={item.evidence_id} value={item.evidence_id}>{item.display_name} · {item.excerpt.slice(0,90)}</option>)}
          </select></label>
          <label>Memory title<input aria-label="Memory title" maxLength={120} value={memoryTitle} onChange={(event) => setMemoryTitle(event.target.value)} /></label></>}
        </div>
        {useRepository && candidates.length > 1 && <section aria-label="Ambiguous source candidates">
          <h3>Choose the exact symbol location</h3>
          {candidates.slice(0,8).map((candidate,index) => <div key={index} className="agent-capability">
            <SelectedSource source={{...candidate,symbol:candidate.name,repo,snapshot,
              digest:graph?.files.find((item) => item.path === candidate.path)?.digest ?? ''}} />
            <button type="button" className="button button-outline" onClick={() => setSource(`${candidate.path}::${candidate.name}`)}>
              Use {candidate.name} in {candidate.path}
            </button></div>)}
        </section>}
        {detail && [issue,batch].includes(workflow) && !eligible.length && <p className="response-meta">Review the current transcript and approve a task in MeetingFlow.</p>}
        <button className="button button-primary" disabled={busy || invalid}>{template ? 'Start template replay' : legacy ? 'Plan and preview' : route==='assisted' ? 'Run experimental read' : 'Run workflow'}</button>
      </form>
      <section className="workspace-surface agent-panel" aria-label="Run history">
        <h2>Recent runs</h2>
        {history.length>0 && <label className="agent-history-filter">Search runs<input type="search" value={historyFilter}
          onChange={(event) => setHistoryFilter(event.target.value)} placeholder="Instruction or status" /></label>}
        {history.length ? <ul className="agent-history">{history.filter((item) =>
          (item.instruction+' '+statusLabel(item.status)).toLowerCase().includes(historyFilter.trim().toLowerCase())).map((item) => <li key={item.id}>
          <Link aria-current={id === item.id ? 'page' : undefined} to={`?run=${item.id}`}>
            <span>{item.instruction}<small className="agent-run-date">{new Date(item.updated_at).toLocaleString()}</small></span><small>{statusLabel(item.status)}</small>
          </Link>
        </li>)}</ul> : <p className="response-meta">Your runs will appear here.</p>}
      </section>
    </div>
    {error && <p role="alert" className="knowledge-warning">{error}</p>}
    {run && <section className="workspace-surface agent-panel agent-run" aria-label="Agent execution" data-vyn-reserved>
      <div className="section-heading"><h2>Execution</h2><span className="agent-status" role="status">{statusLabel(run.status)}</span></div>
      <p className="response-meta">{run.context.route === 'assisted' ? 'Experimental assisted read' : run.context.route === 'direct' ? 'Direct' : 'Local Qwen'} · {run.model_calls} model calls{run.planning_ms !== null && ` · ${run.planning_ms} ms planning`}</p>
      {run.status==='completed' && <div className="agent-controls">
        <Link className="button button-outline" to={`/workspace/teach-once?run=${encodeURIComponent(run.id)}`}>Save as workflow template</Link>
        {(report || preview || savedDrafts) && run.context.collection && <Link className="button button-outline"
          to={`/workspace/artifact-studio?${new URLSearchParams({run:run.id,collection:run.context.collection})}`}>Open result in Artifact Studio</Link>}
      </div>}
      {run.error && <p role="alert" className="knowledge-warning">{run.error}</p>}
      <div className="agent-grid">
        <section aria-label="Execution plan">
          <h3>Execution plan {run.plan && <small>Revision {run.plan.revision}</small>}</h3>
          {run.plan ? <ol className="agent-plan">{run.plan.steps.map((step) => <li key={step.step_id}>
            {toolNames[step.tool] ?? step.tool}
            <small>{run.steps.find((item) => item.step_id === step.step_id)?.status ?? (activeStatuses.has(run.status) || awaiting ? 'queued' : 'not started')}</small>
          </li>)}</ol> : <p className="response-meta">No validated plan yet.</p>}
        </section>
        <section aria-label="Live timeline"><h3>Live timeline</h3>
          <ol className="agent-events">{events.map((event) => <li key={event.seq}>
            <time dateTime={event.at}>{new Date(event.at).toLocaleTimeString()}</time> {event.message}
          </li>)}</ol>
        </section>
      </div>
      {canCancel && <button type="button" className="button button-outline" disabled={busy}
        onClick={() => void act(() => mutate<Run>(`runs/${id}/cancel`, {}))}>Cancel agent run</button>}
      {preview && <section className="agent-preview" aria-label={awaiting ? 'Approval preview' : 'Draft inspector'}>
        <h3>{awaiting ? 'Confirm local draft' : run.status === 'completed' ? 'Verified local draft' : 'Draft preview'}</h3>
        <p><strong>Operation</strong> {preview.operation === 'create' ? 'Create a local draft' : `Update local draft ${preview.target}`}</p>
        <p><strong>Meeting</strong> {preview.task.meeting_title} · transcript version {run.context.transcript_version}</p>
        <p><strong>Task</strong> {preview.task.title}</p>
        <blockquote>{preview.task.quote}</blockquote>
        <SelectedSource key={run.id} source={preview.source} />
        {editing && awaiting ? <form className="knowledge-form" onSubmit={(event) => {
          event.preventDefault()
          void act(() => mutate<Run>(`runs/${id}/preview`, { ...confirm, ...editing }))
        }}>
          <label>Draft title<input required maxLength={220} value={editing.title}
            onChange={(event) => setEditing({ ...editing, title: event.target.value })} /></label>
          <label>Draft description<textarea required maxLength={5500} value={editing.description}
            onChange={(event) => setEditing({ ...editing, description: event.target.value })} /></label>
          <button className="button button-outline" disabled={busy}>Update preview</button>
        </form> : <>
          <p><strong>Title</strong> {preview.title}</p>
          <pre aria-label="Draft description" className="meeting-source">{preview.description}</pre>
        </>}
        <p className="response-meta">The operation stays on this device. No GitHub change will occur.</p>
        {awaiting && <div className="agent-controls">
          {!editing && <button type="button" className="button button-outline" disabled={busy}
            onClick={() => setEditing({ title: preview.title, description: preview.description })}>Edit preview</button>}
          <button type="button" className="button button-outline" disabled={busy}
            onClick={() => void act(() => mutate<Run>(`runs/${id}/reject`, confirm))}>Reject</button>
          <button type="button" className="button button-primary" disabled={busy || !!editing}
            onClick={() => void act(() => mutate<Run>(`runs/${id}/approve`, confirm))}>Confirm and save local draft</button>
        </div>}
        {run.result && 'draft_id' in run.result && <p><strong>Recorded draft ID</strong> <code>{run.result.draft_id}</code> · <Link to={meetingLink}>Open in MeetingFlow</Link></p>}
      </section>}
      {batchPreview && <section className="agent-preview" aria-label="Batch approval preview">
        <h3>Local draft operations</h3>
        {batchPreview.drafts.map((draft) => <article key={draft.target} className="agent-capability">
          <label><input type="checkbox" disabled={busy || !awaiting || (batchPreview.selected.length === 1 && batchPreview.selected.includes(draft.target))}
            checked={batchPreview.selected.includes(draft.target)} onChange={(event) => {
              const selected = event.target.checked ? [...batchPreview.selected,draft.target] : batchPreview.selected.filter((item) => item !== draft.target)
              void act(() => mutate<Run>(`runs/${id}/batch-preview`,{...confirm,selected}))
            }} /> Include {draft.title}</label>
          <p>{draft.operation === 'update' ? 'Update' : 'Create'} local draft</p>
          <pre className="meeting-source">{draft.description}</pre><SelectedSource source={draft.source} />
          {awaiting && (editing?.target === draft.target ? <form className="knowledge-form" onSubmit={(event) => {
            event.preventDefault()
            void act(() => mutate<Run>(`runs/${id}/preview`,{...confirm,...editing}))
          }}>
            <label>Draft title<input required maxLength={220} value={editing.title}
              onChange={(event) => setEditing({...editing,title:event.target.value})} /></label>
            <label>Draft description<textarea required maxLength={5500} value={editing.description}
              onChange={(event) => setEditing({...editing,description:event.target.value})} /></label>
            <button className="button button-outline" disabled={busy}>Update preview</button>
          </form> : <button className="button button-outline" disabled={busy}
            onClick={() => setEditing({title:draft.title,description:draft.description,target:draft.target})}>Edit {draft.title}</button>)}
        </article>)}
        {Object.values(batchPreview.unresolved).map((reason,index) => <p key={index}>{reason}</p>)}
      </section>}
      {memoryPreview && <section className="agent-preview" aria-label="Memory approval preview">
        <h3>{memoryPreview.title}</h3><blockquote className="meeting-source">{memoryPreview.text}</blockquote>
        <Citation item={memoryPreview.evidence} />
        {memoryPreview.related.map((item) => <p key={item.id}><strong>{item.match} · {item.title}</strong> {item.text} {item.origin && `· source ${item.origin}`}</p>)}
      </section>}
      {awaiting && (batchPreview || memoryPreview) && <div className="agent-controls">
        <button className="button button-outline" disabled={busy} onClick={() => void act(() => mutate<Run>(`runs/${id}/reject`,confirm))}>Reject</button>
        <button className="button button-primary" disabled={busy || !!editing} onClick={() => void act(() => mutate<Run>(`runs/${id}/approve`,confirm))}>Confirm selected local changes</button>
      </div>}
      {writes?.drafts.map((item) => <p key={item.draft_id}>Saved draft <code>{item.draft_id}</code> · <Link to={meetingLink}>Open in MeetingFlow</Link></p>)}
      {writes?.memory_id && <p>Saved memory <code>{writes.memory_id}</code> · <Link to="/workspace/memory">Open Intelligent Memory</Link></p>}
      {report && <ReportPanel result={report} repo={run.context.repo} snapshot={run.context.snapshot} />}
    </section>}
  </div>
}
