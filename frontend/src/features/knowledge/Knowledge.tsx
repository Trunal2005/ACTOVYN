import { useEffect, useRef, useState } from 'react'
import { Archive, FileText, Folder, Plus, RefreshCw, Upload } from 'lucide-react'
import { Question } from './Question'
import { jsonRequest, knowledge, runningStates, scoped, type Collection, type Job, type Readiness, type Source } from './client'
import './knowledge.css'

type View = 'documents' | 'memory' | 'workspace'
type PageOutcome = { page:number; status:'embedded'|'ocr'|'blank'|'failed'|'unavailable'|'budget'|'duplicate'|'no_text'|'busy'|'timeout'|'cancelled';
  render_ms:number|null; ocr_ms:number|null; rotation:number|null; duplicate_of:number|null }

const pageLabels:Record<PageOutcome['status'],string> = {
  embedded:'Embedded text',ocr:'Recognized locally',blank:'Blank page',failed:'Extraction failed',
  unavailable:'OCR unavailable',budget:'OCR limit reached',duplicate:'Duplicate page',no_text:'No usable text',
  busy:'OCR busy - retry indexing',timeout:'OCR timed out - retry indexing',cancelled:'OCR cancelled',
}

function PdfPages({ source, collection }: { source:Source; collection:string }) {
  const [open,setOpen] = useState(false)
  const [pages,setPages] = useState<PageOutcome[] | null>()
  useEffect(() => {
    if (!open) return
    const abort = new AbortController()
    setPages(undefined)
    void knowledge<PageOutcome[]>(scoped(`documents/${source.id}/pages`,collection),{signal:abort.signal})
      .then((result) => { if (!abort.signal.aborted) setPages(result) },
            () => { if (!abort.signal.aborted) setPages(null) })
    return () => abort.abort()
  },[source.id,source.status,source.processed_ms,collection,open])
  return <details onToggle={(event) => setOpen(event.currentTarget.open)}>
    <summary>PDF page outcomes</summary>
    {pages?.length ? <ol>{pages.map((page) => <li key={page.page}>
      Page {page.page} · {pageLabels[page.status]}
      {page.duplicate_of!==null && ` · page ${page.duplicate_of}`}
      {!!page.rotation && ` · rotated ${page.rotation}°`}
      {page.ocr_ms!==null && ` · OCR ${page.ocr_ms} ms`}
    </li>)}</ol> : <p className="knowledge-muted">{pages===undefined ? 'Loading page outcomes…' :
      pages===null ? 'Page outcomes are unavailable.' : 'No page outcomes have been recorded.'}</p>}
  </details>
}

export function Knowledge({ view }: { view: View }) {
  const [items, setItems] = useState<Collection[]>([])
  const [collectionId, choose] = useState('personal')
  const [documents, setDocuments] = useState<Source[]>([])
  const [notes, setNotes] = useState<Source[]>([])
  const [selected, select] = useState<string[]>([])
  const [readiness, setReadiness] = useState<Readiness | null>(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)
  const [refresh, setRefresh] = useState(0)
  const [collectionEdit, editCollection] = useState({ name: '', description: '', edit: false })
  const [note, editNote] = useState({ id: '', title: '', text: '', kind: 'note', source_id: '' })
  const [replacement, replaceSource] = useState('')
  const [fileState, setFileState] = useState<string[]>([])
  const [pendingFiles, setPendingFiles] = useState<File[]>([])
  const [sourceFilter, filterSources] = useState('')
  const [jobs, setJobs] = useState<Record<string, Job>>({})
  const fileInput = useRef<HTMLInputElement>(null)
  const collection = items.find(({ id }) => id === collectionId)
  const busySources = [...documents, ...notes].filter((source) => runningStates.has(source.status) && source.job_id)
  const queued = busySources.map((source) => source.job_id!).join(',')
  const allSources = [...documents, ...notes]
  const visibleSources = (view === 'documents' ? documents : view === 'memory' ? notes : allSources)
    .filter((source) => source.name.toLowerCase().includes(sourceFilter.trim().toLowerCase()))

  useEffect(() => {
    const abort = new AbortController()
    knowledge<Collection[]>('collections', { signal: abort.signal }).then(setItems, (failure) => {
      if (!abort.signal.aborted) setError(failure.message)
    })
    knowledge<Readiness>('knowledge/status', { signal: abort.signal }).then(setReadiness, () => {})
    return () => abort.abort()
  }, [refresh])

  useEffect(() => {
    const abort = new AbortController()
    const fetchRows = async () => {
      try {
        const [files, saved] = await Promise.all([
          knowledge<Source[]>(scoped('documents', collectionId, { limit: '100' }), { signal: abort.signal }),
          knowledge<Source[]>(scoped('memory', collectionId, { limit: '100' }), { signal: abort.signal }),
        ])
        if (!abort.signal.aborted) {
          setDocuments(files)
          setNotes(saved)
        }
      } catch (failure) {
        if (!abort.signal.aborted) setError(failure instanceof Error ? failure.message : 'Sources unavailable.')
      }
    }
    void fetchRows()
    const clock = queued ? window.setInterval(() => {
      void fetchRows()
      void Promise.allSettled(queued.split(',').map(async (id) => [id, await knowledge<Job>(scoped(`knowledge/jobs/${id}`, collectionId), { signal: abort.signal })] as const))
        .then((results) => { if (!abort.signal.aborted) setJobs(Object.fromEntries(results.flatMap((result) => result.status === 'fulfilled' ? [result.value] : []))) })
    }, 1250) : undefined
    return () => { abort.abort(); clearInterval(clock) }
  }, [collectionId, queued, refresh])

  function switchCollection(id: string) {
    choose(id); select([]); setDocuments([]); setNotes([]); replaceSource(''); setJobs({}); setFileState([])
    setPendingFiles([]); filterSources('')
    if (fileInput.current) fileInput.current.value = ''
    setMessage(''); setError('')
    editNote({ id: '', title: '', text: '', kind: 'note', source_id: '' })
    editCollection({ name: '', description: '', edit: false })
  }

  async function action(operation: () => Promise<void>) {
    setError('')
    try {
      await operation()
      setRefresh((previous) => previous + 1)
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'The local operation failed.')
    }
  }

  async function uploadFiles() {
    const files = pendingFiles
    if (!files.length || sending) return
    if (files.length > 10 || (replacement && files.length !== 1)) {
      setError(replacement ? 'Pick exactly one file for a new version.' : 'Upload at most ten files per batch.')
      return
    }
    setSending(true); setFileState([]); setError(''); setMessage('')
    for (const file of files) {
      let label: string
      try {
        const data = await knowledge<{ source: Source; duplicate: boolean }>(scoped('documents/upload', collectionId, {
          filename: file.name, ...(replacement ? { replaces: replacement } : {}),
        }), { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: file })
        label = `${file.name}: ${data.duplicate ? 'already stored in this collection' : 'queued for indexing'}`
      } catch (failure) {
        label = `${file.name}: ${failure instanceof Error ? failure.message : 'upload failed'}`
      }
      setFileState((previous) => [...previous, label])
    }
    if (fileInput.current) fileInput.current.value = ''
    setPendingFiles([])
    setSending(false); replaceSource('')
    setRefresh((previous) => previous + 1)
  }

  async function drop(source: Source, isNote: boolean) {
    if (!window.confirm(`Delete “${source.name}” and its indexed evidence from this collection?`)) return
    await action(async () => {
      await knowledge(scoped(`${isNote ? 'memory' : 'documents'}/${source.id}`, collectionId), { method: 'DELETE' })
      select((current) => current.filter((id) => id !== source.id))
      setMessage('Source and search entries removed.')
    })
  }

  const heading = view === 'documents' ? 'Document Intelligence' : view === 'memory' ? 'Intelligent Memory' : 'Knowledge context'
  return <div className="knowledge-page" data-vyn-guide={view === 'documents' ? 'documents' : view === 'memory' ? 'memory' : undefined}>
    <header className="page-heading"><h1>{heading}</h1>
      <p>{view === 'documents' ? 'Index local files and inspect the passages behind each answer.' : view === 'memory' ? 'Keep user-authored notes and approved facts alongside source evidence.' : 'Ask from this collection. General conversation stays separate.'}</p></header>
    <div className="knowledge-toolbar knowledge-scope">
      <label><Folder size={17} /> Collection <select aria-label="Knowledge collection" value={collectionId} disabled={sending} onChange={(event) => switchCollection(event.target.value)}>
        {items.map((entry) => <option key={entry.id} value={entry.id}>{entry.name}</option>)}
      </select></label>
      <span>{readiness ? `${readiness.keyword_engine === 'fts5' ? 'FTS5 keyword' : 'Keyword fallback'} · ${readiness.embedding_ready ? 'Local embeddings ready' : 'Embeddings unavailable'}` : 'Checking local knowledge…'}</span>
    </div>
    {error && <p role="alert" className="knowledge-error">{error}</p>}
    {message && <p role="status" className="knowledge-notice">{message}</p>}
    {view !== 'workspace' && <details className="workspace-surface knowledge-card collection-card">
      <summary>Manage collections</summary>
      {collection?.description && <p>{collection.description}</p>}
      <form className="knowledge-form" onSubmit={(event) => {
        event.preventDefault()
        void action(async () => {
          const result = await knowledge<Collection>(collectionEdit.edit ? `collections/${collectionId}` : 'collections',
            jsonRequest(collectionEdit.edit ? 'PATCH' : 'POST', { name: collectionEdit.name, description: collectionEdit.description }))
          switchCollection(result.id)
          setMessage('Collection saved.')
        })
      }}>
        <label>Name<input value={collectionEdit.name} onChange={(event) => editCollection({ ...collectionEdit, name: event.target.value })} required maxLength={90} /></label>
        <label>Description<textarea rows={2} value={collectionEdit.description} onChange={(event) => editCollection({ ...collectionEdit, description: event.target.value })} maxLength={800} /></label>
        <div className="knowledge-actions">
          <button className="button button-primary" type="submit"><Plus size={15} /> {collectionEdit.edit ? 'Save collection' : 'Create collection'}</button>
          {collection && <button className="button button-outline" type="button" onClick={() => editCollection({ name: collection.name, description: collection.description, edit: true })}>Edit selected</button>}
          {collection && collection.id !== 'personal' && <button type="button" className="button button-outline" onClick={() => {
            if (!window.confirm(`Delete collection “${collection.name}” and all its sources?`)) return
            void action(async () => { await knowledge(`collections/${collection.id}?confirm=${collection.id}`, { method: 'DELETE' }); switchCollection('personal') })
          }}>Delete collection</button>}
        </div>
      </form>
    </details>}
    <div className={`knowledge-grid ${view === 'workspace' ? 'knowledge-grid-inline' : ''}`}>
      <section className="workspace-surface knowledge-card" aria-label={view === 'memory' ? 'Memory library' : 'Source library'}>
        <div className="section-heading">{view === 'memory' ? <Archive size={17} /> : <FileText size={17} />}<h2>{view === 'memory' ? 'Notes and approved facts' : 'Sources'}</h2></div>
        {view === 'documents' && <form className="knowledge-form" onSubmit={(event) => { event.preventDefault(); void uploadFiles() }}>
          <div className="knowledge-drop" onDragOver={(event) => event.preventDefault()} onDrop={(event) => {
            event.preventDefault()
            if (sending || !event.dataTransfer.files.length) return
            if (fileInput.current) fileInput.current.value = ''
            setPendingFiles(Array.from(event.dataTransfer.files))
          }}>
            <label>Upload local files<input ref={fileInput} type="file" accept=".pdf,.docx,.txt,.md,.markdown,.csv,.xlsx" multiple disabled={sending}
              onChange={(event) => setPendingFiles(Array.from(event.target.files ?? []))} /></label>
            <small>{pendingFiles.length ? pendingFiles.map((file) => file.name).join(', ') : 'Drop files here or choose files.'}</small>
          </div>
          <small>PDF text, DOCX, TXT, Markdown, CSV and XLSX · 25 MiB per file · up to 10 files</small>
          <label>Version handling <select value={replacement} onChange={(event) => replaceSource(event.target.value)} disabled={sending}>
            <option value="">Add as a new document</option>
            {documents.filter((source) => source.current).map((source) => <option key={source.id} value={source.id}>New version of {source.name}</option>)}
          </select></label>
          <button type="submit" className="button button-primary" disabled={sending || !collection || !pendingFiles.length}><Upload size={16} />{sending ? 'Uploading…' : 'Upload and index'}</button>
          {fileState.length > 0 && <ul className="knowledge-file-status" aria-live="polite">{fileState.map((text, index) => <li key={index}>{text}</li>)}</ul>}
        </form>}
        {view === 'memory' && <form className="knowledge-form" onSubmit={(event) => {
          event.preventDefault()
          void action(async () => {
            await knowledge(scoped(note.id ? `memory/${note.id}` : 'memory', collectionId),
              jsonRequest(note.id ? 'PATCH' : 'POST', { title: note.title, text: note.text, kind: note.kind, source_id: note.source_id || null }))
            editNote({ id: '', title: '', text: '', kind: 'note', source_id: '' })
            setMessage('Saved to persistent memory. Indexing queued.')
          })
        }}>
          <label>Title<input value={note.title} required maxLength={160} onChange={(event) => editNote({ ...note, title: event.target.value })} /></label>
          <label>Note<textarea aria-label="Note" value={note.text} rows={3} required maxLength={12000} onChange={(event) => editNote({ ...note, text: event.target.value })} /></label>
          <label>Provenance<select value={note.kind} onChange={(event) => editNote({ ...note, kind: event.target.value })}>
            <option value="note">User-authored note</option><option value="fact">User-approved fact</option>
          </select></label>
          <label>Reference document<select value={note.source_id} onChange={(event) => editNote({ ...note, source_id: event.target.value })}>
            <option value="">No document reference</option>{documents.map((source) => <option key={source.id} value={source.id}>{source.name} · v{source.version}</option>)}
          </select></label>
          <button className="button button-primary" disabled={!collection} type="submit">{note.id ? 'Save changes' : 'Save to memory'}</button>
        </form>}
        {allSources.length > 4 && <label className="knowledge-form knowledge-filter">Filter sources by name<input type="search" value={sourceFilter}
          onChange={(event) => filterSources(event.target.value)} /></label>}
        {visibleSources.length === 0 && <p className="knowledge-muted">{sourceFilter ? 'No sources match this name.' : `This collection has no ${view === 'memory' ? 'saved notes' : 'sources'} yet.`}</p>}
        <ul className="knowledge-sources">
          {visibleSources.map((source) => {
            const job = source.job_id ? jobs[source.job_id] : undefined
            return <li key={source.id} id={`knowledge-source-${source.id}`} tabIndex={-1}>
              <label><input type="checkbox" checked={selected.includes(source.id)} disabled={!source.current || !source.chunk_count}
                onChange={(event) => select((current) => event.target.checked ? [...current, source.id] : current.filter((id) => id !== source.id))} />
              <strong>{source.name}</strong></label>
              <small>{source.kind.toUpperCase()} · v{source.version} · {source.status.replaceAll('_', ' ')}
                {job && ` ${job.progress}%`} · {source.chunk_count} {source.chunk_count === 1 ? 'passage' : 'passages'} · {source.vector_count} embedded</small>
              <small className="knowledge-details">{source.bytes >= 1024 ? `${(source.bytes / 1024).toFixed(1)} KiB` : `${source.bytes} B`}</small>
              {source.page_count !== null && <small className="knowledge-details">{source.page_count} {source.page_count === 1 ? 'page' : 'pages'}</small>}
              {source.processed_ms !== null && <small className="knowledge-details">Processed {new Date(source.processed_ms).toLocaleString()}</small>}
              {source.warning && <p className="knowledge-notice">{source.warning}</p>}
              {source.kind==='pdf' && <PdfPages source={source} collection={collectionId} />}
              {source.origin && <p className="knowledge-muted">Reference: {documents.find(({ id }) => id === source.origin)?.name ?? 'source no longer listed'}</p>}
              {view !== 'workspace' && source.kind !== 'meeting' && <div className="knowledge-actions knowledge-source-actions">
                {view === 'memory' && <button className="knowledge-link" type="button" disabled={runningStates.has(source.status)}
                  onClick={() => editNote({ id: source.id, title: source.name, text: source.note ?? '', kind: source.kind, source_id: source.origin ?? '' })}>Edit</button>}
                {view === 'documents' && !runningStates.has(source.status) && <button className="knowledge-link" type="button" onClick={() => void action(async () => {
                  await knowledge(scoped(`documents/${source.id}/reindex`, collectionId), { method: 'POST' })
                })}><RefreshCw size={13} /> {source.status === 'failed' || source.status === 'cancelled' ? 'Retry' : 'Reindex'}</button>}
                {source.job_id && runningStates.has(source.status) && <button className="knowledge-link" type="button" onClick={() => void action(async () => {
                  await knowledge(scoped(`knowledge/jobs/${source.job_id}/cancel`, collectionId), { method: 'POST' })
                })}>Cancel indexing</button>}
                <button className="knowledge-link" type="button" onClick={() => void drop(source, view === 'memory')}>Delete</button>
              </div>}
            </li>
          })}
        </ul>
      </section>
      {collection && <Question key={collection.id} collection={collection} sources={allSources} selected={selected} changeSelection={select} />}
    </div>
  </div>
}
