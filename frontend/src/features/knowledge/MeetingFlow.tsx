import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { AudioLines, ClipboardList, Mic, Square } from 'lucide-react'
import { jsonRequest, knowledge, type Collection, type Evidence, type Result } from './client'
import { prepareMeetingAudio } from './meetingAudio'
import './knowledge.css'
import './meeting.css'
import { AudioWaveform } from './AudioWaveform'

const speechLanguages = { auto: 'Auto-detect', en: 'English', hi: 'Hindi' } as const
type SpeechLanguage = keyof typeof speechLanguages
type Meeting = { id: string; title: string; mode: 'audio' | 'transcript'; version: number; status: string; warning: string | null; language: string | null; language_hint: SpeechLanguage }
type Segment = { text: string; speaker: string | null; start_ms: number | null; end_ms: number | null; uncertain?: boolean }
type Finding = { id: string; kind: string; title: string; quote: string; evidence_id: string; owner: string | null; deadline: string | null; review: string; draft: string | null; association: string | null }
type Detail = Meeting & { selected_version: number; versions: number[]; segments: Segment[]; findings: Finding[];
  reviewed_at: string | null; speech_config: { language: SpeechLanguage; reported_language: string | null } | null }
type TaskRepo = { id: string; name: string }
type RepoSnapshot = { id: string; fingerprint: string; commit_sha: string | null }
type RepoGraph = { files: { path: string }[]; symbols: { path: string; name: string }[] }

function timecode(value: number) {
  return `${Math.floor(value / 60000)}:${String(Math.floor(value / 1000) % 60).padStart(2, '0')}`
}

const put = (data: object): RequestInit => ({ ...jsonRequest('POST', data), method: 'PUT' })

function SpeechLanguageOptions() {
  return <>{Object.entries(speechLanguages).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</>
}

export function MeetingFlow({ embedded = false }: { embedded?: boolean }) {
  const [params] = useSearchParams()
  const targetMeeting = embedded ? null : params.get('meeting')
  const [collections, setCollections] = useState<Collection[]>([])
  const [collection, setCollection] = useState((embedded ? null : params.get('collection')) ?? 'personal')
  const [meetings, setMeetings] = useState<Meeting[]>([])
  const [meetingsLoading, setMeetingsLoading] = useState(true)
  const [id, setId] = useState('')
  const [detail, setDetail] = useState<Detail | null>(null)
  const [input, setInput] = useState<'transcript' | 'recording'>('recording')
  const [text, setText] = useState('')
  const [title, setTitle] = useState('')
  const [language, setLanguage] = useState<SpeechLanguage>('auto')
  const [retryLanguage, setRetryLanguage] = useState<SpeechLanguage>('auto')
  const [ready, setReady] = useState<boolean | null>(null)
  const [media, setMedia] = useState<Blob | null>(null)
  const [recording, setRecording] = useState(false)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [edit, setEdit] = useState<Segment[] | null>(null)
  const [query, setQuery] = useState('')
  const [transcriptFilter, setTranscriptFilter] = useState('')
  const [answer, setAnswer] = useState<Result | null>(null)
  const [citation, setCitation] = useState<Evidence | null>(null)
  const [match, setMatch] = useState(-1)
  const recorder = useRef<MediaRecorder | null>(null)
  const active = useRef(true)
  const recordTimer = useRef<number>(0)
  const player = useRef<HTMLAudioElement>(null)
  const scope = `collection=${encodeURIComponent(collection)}`
  const route = `meetings/${id}`
  const currentTranscript = !!detail && detail.selected_version === detail.version
  const canApprove = detail?.mode !== 'audio' || !!detail.reviewed_at

  useEffect(() => { setRetryLanguage(detail?.language_hint ?? 'auto') }, [detail?.id, detail?.language_hint])

  useEffect(() => {
    active.current = true
    void knowledge<Collection[]>('collections').then(setCollections, () => setError('Collections could not be loaded.'))
    void knowledge<{ ready: boolean }>('speech/status').then((value) => setReady(value.ready), () => setReady(false))
    return () => {
      active.current = false
      window.clearTimeout(recordTimer.current)
      recorder.current?.stream.getTracks().forEach((track) => track.stop())
      if (recorder.current?.state === 'recording') recorder.current.stop()
    }
  }, [])

  useEffect(() => {
    const stop = new AbortController()
    setMeetingsLoading(true)
    setMeetings([]); setId(''); setDetail(null); setAnswer(null); setCitation(null); setEdit(null)
    void knowledge<Meeting[]>(`meetings?${scope}`, { signal:stop.signal }).then((items) => {
      if (stop.signal.aborted) return
      setMeetings((current) => [...current,...items.filter((item) => !current.some((saved) => saved.id === item.id))])
      setId((current) => current || items.find((item) => item.id === targetMeeting)?.id || items[0]?.id || '')
    }, (failure: Error) => { if (!stop.signal.aborted) setError(failure.message) })
      .finally(() => { if (!stop.signal.aborted) setMeetingsLoading(false) })
    return () => stop.abort()
  }, [scope, targetMeeting])

  useEffect(() => {
    const stop = new AbortController()
    setDetail(null); setAnswer(null); setCitation(null); setEdit(null); setMatch(-1); setTranscriptFilter('')
    if (id) void knowledge<Detail>(`${route}?${scope}`, { signal: stop.signal }).then(setDetail, (failure: Error) => {
      if (!stop.signal.aborted) setError(failure.message)
    })
    return () => stop.abort()
  }, [id, route, scope])

  async function refresh(version?: number) {
    setDetail(await knowledge<Detail>(`${route}?${scope}${version === undefined ? '' : `&version=${version}`}`))
  }

  async function run(phase: string, work: () => Promise<void>) {
    setError(''); setBusy(phase)
    try { await work() } catch (failure) { setError(failure instanceof Error ? failure.message : 'The local operation failed.') }
    finally { setBusy('') }
  }

  async function record() {
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) { setError('Microphone capture requires a supported local browser.'); return }
    setError('')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio:true,video:false })
      if (!active.current) { stream.getTracks().forEach((track) => track.stop()); return }
      try {
        const target = new MediaRecorder(stream)
        const chunks: Blob[] = []
        let bytes=0
        target.ondataavailable = (event) => {
          chunks.push(event.data); bytes += event.data.size
          if (bytes > 95 * 1024 * 1024 && target.state === 'recording') target.stop()
        }
        target.onstop = () => {
          window.clearTimeout(recordTimer.current)
          stream.getTracks().forEach((track) => track.stop())
          recorder.current = null
          if (active.current) { setRecording(false); setMedia(new Blob(chunks,{type:target.mimeType})) }
        }
        recorder.current = target
        target.start(1000)
        setRecording(true); setMedia(null)
        recordTimer.current = window.setTimeout(() => { if (target.state === 'recording') target.stop() }, 29 * 60 * 1000)
      } catch (failure) { stream.getTracks().forEach((track) => track.stop()); throw failure }
    } catch { setError('Microphone access was denied or the device is unavailable.') }
  }

  async function create() {
    const created = input === 'transcript'
      ? await knowledge<Meeting>(`meetings/transcript?${scope}`,jsonRequest('POST',{title,text}))
      : await knowledge<Meeting>(`meetings/audio?${scope}&${new URLSearchParams({title,language})}`,{
          method:'POST',headers:{'Content-Type':'audio/wav'},body:await prepareMeetingAudio(media!)})
    setMeetings((previous) => [created,...previous]); setId(created.id); setTitle(''); setText(''); setMedia(null)
  }

  async function inspect(evidenceId: string) {
    const evidence = await knowledge<Evidence>(`knowledge/evidence/${evidenceId}?${scope}`)
    setCitation(evidence); setMatch(Number(evidence.location.line)-1)
  }

  function jump(index: number, segment: Segment) {
    setMatch(index)
    if (player.current && segment.start_ms !== null) {
      player.current.currentTime = segment.start_ms / 1000
      void player.current.play().catch(() => {})
    }
  }

  function updateSegment(index: number, change: Partial<Segment>) {
    setEdit((entries) => entries?.map((item,position) => position === index ? {...item,...change} : item) ?? null)
  }

  return <div className="knowledge-page" data-vyn-guide="meeting-flow" data-vyn-reserved>
    <header className="page-heading"><h1>{embedded ? 'Meeting context' : 'MeetingFlow'}</h1>
      <p>{embedded ? 'Ask from the selected meeting transcript.' : 'Transcribe local recordings, review the evidence, and turn commitments into editable drafts.'}</p></header>
    <div className="knowledge-toolbar knowledge-scope"><label>Meeting collection<select value={collection} disabled={!!busy || recording} onChange={(event) => setCollection(event.target.value)}>
      {collections.map((entry) => <option key={entry.id} value={entry.id}>{entry.name}</option>)}</select></label>
      {!embedded && <span>{ready === null ? 'Checking local speech' : ready ? 'Whisper CPU ready · English, Hindi, auto' : 'Speech unavailable · transcript import works'}</span>}</div>
    {error && <p role="alert" className="knowledge-error">{error}</p>}
    {busy && <p role="status" className="knowledge-notice">{busy}</p>}
    {!embedded && <details className="workspace-surface knowledge-card collection-card" open={!meetingsLoading && meetings.length === 0}>
      <summary>New meeting</summary>
      <form className="knowledge-form" onSubmit={(event) => { event.preventDefault(); void run('Saving meeting locally…',create) }}>
        <div className="meeting-fields"><label>Meeting title<input value={title} onChange={(event) => setTitle(event.target.value)} maxLength={150} required /></label>
          <label>Input method<select value={input} disabled={recording || !!busy} onChange={(event) => setInput(event.target.value as typeof input)}><option value="recording">Audio or microphone</option><option value="transcript">Existing transcript</option></select></label></div>
        {input === 'transcript' ? <><label>Transcript file<input type="file" accept=".txt,.md" onChange={(event) => { const file = event.target.files?.[0]; if (file && file.size <= 180000) void file.text().then(setText); else if (file) setError('Transcript exceeds the text limit.') }} /></label>
          <label>Transcript text<textarea aria-label="Transcript text" rows={5} value={text} maxLength={64000} onChange={(event) => setText(event.target.value)} /></label></> : <>
          <div className="meeting-fields"><label>Audio file<input type="file" accept=".wav,audio/wav" disabled={recording || !!busy} onChange={(event) => setMedia(event.target.files?.[0] ?? null)} /></label>
            <label>Speech language<select value={language} onChange={(event) => setLanguage(event.target.value as SpeechLanguage)}><SpeechLanguageOptions /></select></label></div>
          <div className="knowledge-actions"><button type="button" className="button button-outline" disabled={!!busy} onClick={() => recording ? recorder.current?.stop() : void record()}>{recording ? <Square size={15}/> : <Mic size={15}/>} {recording ? 'Stop recording' : 'Record microphone'}</button>
            {recording && <span className="knowledge-notice" role="status">Microphone recording</span>}{media && <small>Recording selected · save to store it locally</small>}</div></>}
        <button className="button button-primary" disabled={!!busy || recording || !title.trim() || (input === 'transcript' ? !text.trim() : !media)}>Save meeting</button>
      </form>
    </details>}
    <div className="meeting-fields knowledge-form knowledge-scope"><label>Meeting history<select value={id} disabled={!!busy || recording} onChange={(event) => setId(event.target.value)}><option value="">Select a meeting</option>
      {meetings.map((meeting) => <option key={meeting.id} value={meeting.id}>{meeting.title}</option>)}</select></label>
      {detail && <label>Transcript version<select value={detail.selected_version} disabled={!!busy || !!edit} onChange={(event) => void run('Reading saved transcript…',async () => { setCitation(null); await refresh(Number(event.target.value)) })}>
        {detail.versions.length === 0 && <option value={0}>No transcript</option>}{detail.versions.map((version) => <option key={version} value={version}>Version {version}</option>)}</select></label>}</div>
    {detail && <div className="knowledge-grid meeting-grid">
      <section className="workspace-surface knowledge-card">
        <div className="section-heading"><AudioLines size={18}/><h2>Transcript</h2></div>
        <p className="knowledge-muted">{detail.status.replaceAll('_',' ')}
          {detail.speech_config && ` · ${speechLanguages[detail.speech_config.language]} selected${detail.speech_config.reported_language ? ` · Whisper reported ${detail.speech_config.reported_language}` : ''}`}</p>
        {detail.warning && <p className="knowledge-notice">{detail.warning}</p>}
        {detail.mode === 'audio' && <><audio aria-label="Meeting audio" ref={player} controls preload="metadata" src={`/api/v1/${route}/audio?${scope}`} /><AudioWaveform key={`${route}?${scope}`} source={`/api/v1/${route}/audio?${scope}`} /></>}
        {detail.mode === 'audio' && <>
          <p className="knowledge-notice">Automatic transcription may contain errors. Review names, deadlines and technical terms before approving tasks.</p>
          <p className="knowledge-muted">The Hindi and English–Hindi diagnostic recordings had substantial errors. Auto-detect may miss speech when languages switch.</p>
          {detail.selected_version > 0 && <p role="status" className="knowledge-muted">
            {currentTranscript ? 'Current' : 'Historical'} transcript · {detail.reviewed_at ? 'Reviewed' : 'Review required'}
          </p>}
          {!embedded && currentTranscript && <label className="knowledge-form">Language for next transcription<select value={retryLanguage} disabled={!!busy || !!edit}
            onChange={(event) => setRetryLanguage(event.target.value as SpeechLanguage)}><SpeechLanguageOptions /></select></label>}
        </>}
        {!embedded && <div className="knowledge-actions meeting-actions">
          {detail.mode === 'audio' && currentTranscript && <button className="button button-primary" disabled={!ready || !!busy || !!edit} onClick={() => void run('Transcribing on this device…',async () => {
            try {
              await knowledge(`${route}/transcribe?${scope}&language=${retryLanguage}`,{method:'POST',signal:AbortSignal.timeout(1_250_000)})
              setCitation(null); setAnswer(null)
            } finally { await refresh() }
          })}>{detail.version ? 'Retry transcription' : 'Transcribe locally'}</button>}
          {detail.mode === 'audio' && currentTranscript && detail.version > 0 && !detail.reviewed_at && <button className="button button-outline"
            disabled={!!busy || !!edit} onClick={() => void run('Confirming transcript review…',async () => {
              await knowledge(`${route}/transcript/review?${scope}`,jsonRequest('POST',{version:detail.version})); await refresh()
            })}>Mark transcript reviewed</button>}
          {busy.startsWith('Transcribing') && <button className="button button-outline" onClick={() => void knowledge(`${route}/cancel?${scope}`,{method:'POST'}).catch((failure: Error) => setError(failure.message))}>Cancel transcription</button>}
          {detail.version > 0 && detail.version === detail.selected_version && !edit && <button className="button button-outline" disabled={!!busy} onClick={() => setEdit(detail.segments)}>Correct transcript</button>}
          {detail.version > 0 && detail.version === detail.selected_version && <button className="button button-outline" disabled={!!busy} onClick={() => void run('Indexing transcript embeddings locally…',async () => {
            await knowledge(`${route}/embed?${scope}`,{method:'POST'})
          })}>Embed next batch</button>}
          {!busy && <button className="knowledge-link" onClick={() => { if (window.confirm(`Delete meeting “${detail.title}” and its evidence?`)) void run('Deleting meeting…',async () => {
            await knowledge(`${route}?${scope}`,{method:'DELETE'}); setMeetings(meetings.filter((item) => item.id !== id)); setId('')
          }) }}>Delete meeting</button>}
        </div>}
        {edit ? <div className="meeting-transcript knowledge-form">{edit.map((entry,index) => <div key={index} className="knowledge-form"><label>Segment {index+1}<textarea aria-label={`Segment ${index+1}`} value={entry.text} rows={2} onChange={(event) => updateSegment(index,{text:event.target.value})} /></label>
          <div className="meeting-fields"><label>Speaker label<input value={entry.speaker ?? ''} maxLength={100} onChange={(event) => updateSegment(index,{speaker:event.target.value || null})} /></label>
            <label className="meeting-checkbox"><input type="checkbox" checked={entry.uncertain ?? false} onChange={(event) => updateSegment(index,{uncertain:event.target.checked})} /> Mark uncertain</label></div></div>)}
          <div className="knowledge-actions"><button className="button button-primary" disabled={!!busy} onClick={() => void run('Saving transcript revision…',async () => {
            await knowledge(`${route}/transcript?${scope}`,put({version:detail.version,segments:edit})); setEdit(null); setCitation(null); setAnswer(null); await refresh()
          })}>Save correction</button><button className="button button-outline" disabled={!!busy} onClick={() => setEdit(null)}>Discard edit</button></div></div>
          : <>{detail.segments.length > 0 && <label className="knowledge-form meeting-question">Search transcript<input type="search" value={transcriptFilter} onChange={(event) => setTranscriptFilter(event.target.value)} /></label>}
          <ol className="meeting-transcript">{detail.segments.map((entry,index) => (index === match || `${entry.speaker ?? ''} ${entry.text}`.toLowerCase().includes(transcriptFilter.toLowerCase())) && <li key={index} className={index === match ? 'meeting-highlight' : ''}>
            <button className="knowledge-link" onClick={() => jump(index,entry)}>{entry.start_ms === null ? `Line ${index+1}` : timecode(entry.start_ms)}</button>
            <p>{entry.speaker && <strong>{entry.speaker} · </strong>}{entry.text}{entry.uncertain && <small className="knowledge-notice"> · Marked uncertain</small>}</p></li>)}</ol></>}
        {citation && <aside className="evidence-inspector" aria-label="Meeting evidence"><h3>Evidence · revision {citation.source_version}</h3><p>{citation.excerpt}</p>
          {typeof citation.location.start_ms === 'number' && <button className="knowledge-link" onClick={() => jump(Number(citation.location.line)-1,{text:citation.excerpt,start_ms:Number(citation.location.start_ms),end_ms:null,speaker:null})}>Play cited timestamp</button>}
          <button className="knowledge-link" onClick={() => setCitation(null)}>Close evidence</button></aside>}
      </section>
      <section className="workspace-surface knowledge-card"><div className="section-heading"><ClipboardList size={18}/><h2>{embedded ? 'Ask the meeting' : 'Review and follow up'}</h2></div>
        {!embedded && <button className="button button-primary" disabled={!!busy || !detail.version || detail.selected_version !== detail.version} onClick={() => void run('Checking transcript evidence with local Qwen…',async () => {
          try { await knowledge(`${route}/analyze?${scope}`,{method:'POST',signal:AbortSignal.timeout(190_000)}) } finally { await refresh() }
        })}>Analyze meeting</button>}
        {!embedded && detail.findings.length > 0 && <><h3>Meeting overview</h3><p className="knowledge-muted">{detail.findings.filter((item) => item.kind === 'decision').length} decisions · {detail.findings.filter((item) => item.kind === 'action').length} action items · {detail.findings.filter((item) => item.kind === 'blocker').length} blockers</p>
          {detail.findings.map((item) => <div className="meeting-finding" key={item.id} data-meeting-finding={item.id}>
            <small>{item.kind === 'action' ? 'Action item' : item.kind}</small><p>{item.title}</p>
            <button className="knowledge-link" onClick={() => void run('Opening evidence…',() => inspect(item.evidence_id))}>Supporting evidence</button>
            {item.kind === 'action' && (detail.version === detail.selected_version
              ? <TaskReview item={item} root={`${route}/actions/${item.id}`} scope={scope} busy={!!busy || !!edit} canApprove={canApprove} run={run} refresh={refresh} />
              : <><p className="knowledge-muted">{item.owner || 'Owner unspecified'} · {item.deadline || 'Deadline unspecified'} · Historical {item.review.replaceAll('_',' ')}</p>
                {item.draft !== null && <details><summary>Historical local draft</summary><pre className="meeting-source">{item.draft}</pre></details>}</>)}
          </div>)}</>}
        <form className="knowledge-form meeting-question" onSubmit={(event) => { event.preventDefault(); void run('Retrieving scoped meeting evidence…',async () => {
          setAnswer(await knowledge<Result>(`${route}/ask?${scope}`,jsonRequest('POST',{query})))
        }) }}><label>Question about this meeting<textarea aria-label="Question about this meeting" value={query} rows={2} maxLength={300} onChange={(event) => setQuery(event.target.value)} /></label>
          <button className="button button-outline" disabled={!!busy || !detail.version || detail.selected_version !== detail.version || query.trim().length < 2}>Ask meeting</button></form>
        {answer && <div className="knowledge-answer"><p>{answer.answer}</p>{answer.citations?.map(({evidence}) => <button key={evidence.evidence_id} className="knowledge-link" onClick={() => void run('Opening evidence…',() => inspect(evidence.evidence_id))}>Transcript line {evidence.location.line}</button>)}</div>}
      </section>
    </div>}
    {!detail && !id && <p className="knowledge-muted" role="status">{meetingsLoading ? 'Loading meetings…' : 'No meetings in this collection yet.'}</p>}
  </div>
}

function TaskReview({item,root,scope,busy,canApprove,run,refresh}: {item:Finding; root:string; scope:string; busy:boolean; canApprove:boolean; run:(phase:string,operation:()=>Promise<void>)=>Promise<void>; refresh:()=>Promise<void>}) {
  const [title,setTitle]=useState(item.title), [owner,setOwner]=useState(item.owner ?? ''), [deadline,setDeadline]=useState(item.deadline ?? '')
  const [review,setReview]=useState(item.review), [draft,setDraft]=useState(item.draft ?? '')
  const [repos,setRepos]=useState<TaskRepo[]>([]), [repo,setRepo]=useState(''), [snapshots,setSnapshots]=useState<RepoSnapshot[]>([]), [snapshot,setSnapshot]=useState('')
  const [graph,setGraph]=useState<RepoGraph | null>(null), [path,setPath]=useState(''), [symbol,setSymbol]=useState('')
  const association = item.association ? JSON.parse(item.association) as { repo:string; snapshot:string; path:string; line:number } : null
  const [source,showSource]=useState('')
  const canEditDraft = canApprove && item.review === 'approved'
  useEffect(() => { setDraft(item.draft ?? '') },[item.draft])
  useEffect(() => { if (repo) void knowledge<RepoSnapshot[]>(`repositories/${repo}/snapshots`).then((value) => {setSnapshots(value);setSnapshot(value[0]?.id ?? '')},()=>{}); else {setSnapshots([]);setSnapshot('')} },[repo])
  useEffect(() => { setGraph(null);setPath('');setSymbol(''); if (snapshot && repo) void knowledge<RepoGraph>(`repositories/${repo}/${snapshot}/graph`).then(setGraph,()=>{}) },[repo,snapshot])
  return <details className="meeting-review" onToggle={(event) => { if (event.currentTarget.open && repos.length === 0) void knowledge<TaskRepo[]>('repositories').then(setRepos,()=>{}) }}>
    <summary>{item.owner || 'Owner unspecified'} · {item.deadline || 'Deadline unspecified'} · {item.review}</summary>
    <div className="knowledge-form">
      <label>Task title<input value={title} maxLength={250} onChange={(event) => setTitle(event.target.value)} /></label>
      <div className="meeting-fields"><label>Owner<input value={owner} placeholder="Unspecified" onChange={(event) => setOwner(event.target.value)} /></label>
        <label>Deadline as stated<input value={deadline} placeholder="Unspecified" onChange={(event) => setDeadline(event.target.value)} /></label></div>
      {!canApprove && <p className="knowledge-notice">Mark the current transcript reviewed to approve this task.</p>}
      <label>Review state<select value={review} onChange={(event) => setReview(event.target.value)}>{['proposed','needs_review','approved','rejected'].map((value) => <option key={value} disabled={value === 'approved' && !canApprove}>{value}</option>)}</select></label>
      <button className="button button-outline" disabled={busy || !title.trim() || (review === 'approved' && !canApprove)} onClick={() => void run('Saving task review…',async () => {
        await knowledge(`${root}?${scope}`,jsonRequest('PATCH',{title,owner:owner || null,deadline:deadline || null,review})); await refresh()
      })}>Save task review</button>
      <label>Task repository<select aria-label="Task repository" value={repo} onChange={(event) => setRepo(event.target.value)}><option value="">Select repository</option>{repos.map((entry) => <option value={entry.id} key={entry.id}>{entry.name}</option>)}</select></label>
      {repo && <label>Repository snapshot<select aria-label="Repository snapshot" value={snapshot} onChange={(event) => setSnapshot(event.target.value)}>{snapshots.map((entry) => <option key={entry.id} value={entry.id}>{(entry.commit_sha ?? entry.fingerprint).slice(0,12)}</option>)}</select></label>}
      {graph && <label>Repository file<select aria-label="Repository file" value={path} onChange={(event) => {setPath(event.target.value);setSymbol('')}}><option value="">Select verified file</option>{graph.files.map((entry) => <option key={entry.path}>{entry.path}</option>)}</select></label>}
      {path && <label>Repository symbol<select aria-label="Repository symbol" value={symbol} onChange={(event) => setSymbol(event.target.value)}><option value="">File only</option>{graph?.symbols.filter((entry) => entry.path === path).map((entry,index) => <option key={`${entry.name}-${index}`}>{entry.name}</option>)}</select></label>}
      <button className="button button-outline" disabled={!path || busy || !canEditDraft} onClick={() => void run('Linking verified source…',async () => {
        await knowledge(`${root}/association?${scope}`,put({repo,snapshot,path,symbol:symbol||null})); await refresh()
      })}>Link source and create local draft</button>
      {association && <><button className="knowledge-link" onClick={() => void run('Opening linked source…',async () => {
        const file=await knowledge<{content:string}>(`repositories/${association.repo}/${association.snapshot}/source?${new URLSearchParams({path:association.path})}`)
        showSource(file.content.split('\n').slice(Math.max(0,association.line-2),association.line+4).join('\n'))
      })}>{association.path}:{association.line}</button>{source && <pre className="meeting-source">{source}</pre>}</>}
      {item.draft !== null && <><label>Local issue draft<textarea aria-label="Local issue draft" value={draft} readOnly={!canEditDraft} onChange={(event) => setDraft(event.target.value)} rows={5} maxLength={6000} /></label>
        <button className="button button-outline" disabled={busy || !canEditDraft} onClick={() => void run('Saving draft on this device…',async () => {
          await knowledge(`${root}/draft?${scope}`,put({text:draft})); await refresh()
        })}>Save local draft</button><button className="knowledge-link" disabled={!canEditDraft} onClick={() => void run('Copying local draft…',async () => { await navigator.clipboard.writeText(draft) })}>Copy draft</button></>}
    </div>
  </details>
}
