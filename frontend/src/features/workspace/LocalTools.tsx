import { useState } from 'react'
import { ArrowUpRight, Download, Plus } from 'lucide-react'
import { Link } from 'react-router-dom'

type Draft = { id:string; title:string; content:string; version:number }
const empty: Draft = { id:'',title:'',content:'',version:0 }

function readDrafts(key: string): Draft[] {
  const raw = localStorage.getItem(key)
  if (raw===null) return []
  const value: unknown = JSON.parse(raw)
  if (!Array.isArray(value) || !value.every((row) => row && typeof row.id==='string' &&
      typeof row.title==='string' && typeof row.content==='string' && Number.isSafeInteger(row.version))) {
    throw new Error('Invalid local library.')
  }
  return value
}

function download(title:string,content:string,extension:'md'|'txt') {
  const filename = title.trim().replace(/[^\p{L}\p{N} _-]/gu,'_').slice(0,70) || 'actovyn-draft'
  const url = URL.createObjectURL(new Blob([content],{type:'text/plain;charset=utf-8'}))
  const link = document.createElement('a')
  link.href = url
  link.download = `${filename}.${extension}`
  link.click()
  window.setTimeout(() => URL.revokeObjectURL(url),1000)
}

function DraftLibrary({ templates }: { templates:boolean }) {
  const key = templates ? 'actovyn.templates.v1' : 'actovyn.artifacts.v1'
  const [library,setLibrary] = useState<Draft[] | null>(() => {
    try { return readDrafts(key) } catch { return null }
  })
  const [draft,setDraft] = useState<Draft>(empty)
  const [saved,setSaved] = useState('')
  const [error,setError] = useState('')
  const [preview,setPreview] = useState(false)
  const [format,setFormat] = useState<'md'|'txt'>('md')
  const singular = templates ? 'template' : 'artifact'
  const limit = templates ? 800 : 60_000
  const record = library?.find((item) => item.id===draft.id)
  const modified = draft.title!== (record?.title ?? '') || draft.content!== (record?.content ?? '')

  function select(next: Draft) {
    if (modified && !window.confirm('Discard your unsaved edits?')) return
    setDraft(next); setSaved(''); setError(''); setPreview(false)
  }

  function persist(next: Draft | null) {
    setError(''); setSaved('')
    try {
      const current = readDrafts(key)
      if (draft.id && current.find((item) => item.id===draft.id)?.version!==draft.version) {
        setLibrary(current)
        throw new Error('This item has changed in another tab. Reopen it before saving.')
      }
      const remaining = current.filter((item) => item.id!==draft.id)
      if (next && remaining.length>=30) throw new Error('This library can hold up to 30 saved items.')
      const updated = next ? [next,...remaining] : remaining
      localStorage.setItem(key,JSON.stringify(updated))
      setLibrary(updated)
      setDraft(next ?? empty)
      setSaved(next ? 'Saved in this browser.' : 'Deleted.')
    } catch (failure) {
      setError(failure instanceof Error && ['This item','This library'].some((prefix) => failure.message.startsWith(prefix)) ?
        failure.message : 'Changes could not be saved. Your current edits are still open.')
    }
  }

  return <div className="module-page tool-editor">
    <header className="page-heading" data-vyn-guide={templates ? 'teach-once' : 'artifact-studio'}>
      <h1>{templates ? 'Teach Once' : 'Artifact Studio'}</h1>
      <p>{templates ? 'Save instructions you use often. Each use opens Action Agent for fresh context and approval.' :
        'Write and export text or Markdown drafts. Saved drafts stay in this browser.'}</p>
    </header>
    <div className="tool-editor-layout">
      <nav className="workspace-surface tool-library" aria-label={templates ? 'Saved templates' : 'Saved artifacts'} data-vyn-reserved>
        <button type="button" className="button button-outline" onClick={() => select(empty)}><Plus size={16} /> New {singular}</button>
        {library===null ? <p role="alert">The browser library could not be read.</p> : !library.length ?
          <p>No saved {singular}s yet.</p> : <ul>{library.map((item) => <li key={item.id}>
            <button type="button" aria-pressed={item.id===draft.id} onClick={() => select(item)}>
              <strong>{item.title}</strong><small>Version {item.version}</small>
            </button>
          </li>)}</ul>}
      </nav>
      <form className="workspace-surface tool-edit-form" data-vyn-reserved onSubmit={(event) => {
        event.preventDefault()
        const title = draft.title.trim()
        if (!title || !draft.content.trim() || draft.content.length>limit) return
        persist({...draft,title,id:draft.id || crypto.randomUUID(),version:draft.version+1})
      }}>
        <label><span id="local-draft-title">Title</span><input aria-labelledby="local-draft-title" required maxLength={90} value={draft.title}
          onChange={(event) => setDraft({...draft,title:event.target.value})} /></label>
        <label><span id="local-draft-content">{templates ? 'Instruction' : 'Content'}</span><textarea
          aria-labelledby="local-draft-content" required maxLength={limit} value={draft.content}
          rows={templates ? 6 : 12} onChange={(event) => setDraft({...draft,content:event.target.value})} /></label>
        <div className="tool-edit-actions">
          <button className="button button-primary" disabled={library===null || !modified || !draft.title.trim() || !draft.content.trim()}>Save {singular}</button>
          {templates ? (draft.content.trim() && <Link className="button button-outline" to="/workspace/action-agent" state={{instruction:draft.content}}>
            Open in Action Agent <ArrowUpRight size={15} /></Link>) : <>
            <button className="button button-outline" type="button" aria-pressed={preview} onClick={() => setPreview(!preview)}>Text preview</button>
            <label>Export format<select value={format} onChange={(event) => setFormat(event.target.value==='txt' ? 'txt' : 'md')}>
              <option value="md">Markdown (.md)</option><option value="txt">Text (.txt)</option></select></label>
            <button className="button button-outline" type="button" disabled={!draft.content.trim()} onClick={() => download(draft.title,draft.content,format)}>
              <Download size={16} /> Download</button>
          </>}
          {draft.id && <button className="button button-outline" type="button" onClick={() => {
            if (window.confirm(`Delete this saved ${singular}?`)) persist(null)
          }}>Delete</button>}
        </div>
        {preview && <pre className="tool-preview" aria-label="Plain text preview">{draft.content || 'Your draft preview will appear here.'}</pre>}
        {saved && <p role="status">{saved}</p>}
        {error && <p role="alert">{error}</p>}
      </form>
    </div>
  </div>
}

export function TeachOnce() { return <DraftLibrary templates /> }
export function ArtifactStudio() { return <DraftLibrary templates={false} /> }
