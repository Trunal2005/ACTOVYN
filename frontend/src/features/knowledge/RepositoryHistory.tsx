import { useState } from 'react'
import { knowledge } from './client'

type Commit = {
  sha:string; parents:string[]; date:string; author:string; title:string; patch_status:string; patch?:string|null
  files:{path:string;added:number|null;removed:number|null}[]
}
type History = {head:string; branch:string; limits?:string; limited:boolean; commits:Commit[]; imported_at:string}
type Detail = {
  kind:'pull'|'issue'; number:number; title:string; body:string; state:string; fetched_at:string
  base_sha:string|null; head_sha:string|null; limited:boolean
  comments:{author:string;body:string}[]; reviews:{author:string;body:string;state:string}[]
  inline_comments:{author:string;body:string;path:string}[]
  files:{path:string;status:string;additions:number;deletions:number;patch:string|null}[]
}

export function RepositoryHistory({repo,remote}:{repo:string;remote:string|null}) {
  const [history,setHistory] = useState<History|null>()
  const [selected,setSelected] = useState<Commit|null>(null)
  const [file,setFile] = useState<File|null>(null)
  const [filter,setFilter] = useState('')
  const [kind,setKind] = useState<'pull'|'issue'>('pull')
  const [number,setNumber] = useState('')
  const [detail,setDetail] = useState<Detail|null>(null)
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  const base=`repositories/${repo}`

  async function perform(operation:()=>Promise<void>) {
    setBusy(true); setError('')
    try {await operation()}
    catch (failure) {setError((failure as Error).message)}
    finally {setBusy(false)}
  }

  return <section className="workspace-surface knowledge-card repo-comparison" aria-label="Development history">
    <h2>Development history</h2>
    <details onToggle={(event) => {
      if (event.currentTarget.open && history===undefined) void perform(async () => {
        setHistory(await knowledge<History|null>(`${base}/history`))
      })
    }}>
      <summary>Local Git bundle</summary>
      <p className="knowledge-muted">Import an explicitly selected bundle. Results describe the bundle's Git commits. The source snapshot is selected separately.</p>
      <p className="knowledge-muted">In the chosen Git checkout, create a self-contained bundle with <code>git bundle create actovyn-history.bundle HEAD</code>.</p>
      <div className="knowledge-form">
        <label>Git bundle<input type="file" aria-label="Git bundle" accept=".bundle,application/octet-stream"
          disabled={busy} onChange={(event) => setFile(event.target.files?.[0] ?? null)} /></label>
        <button type="button" className="button button-outline" disabled={!file || busy} onClick={() => {
          if (!file) return
          void perform(async () => {
            setHistory(await knowledge<History>(`${base}/history`,{
              method:'POST',headers:{'Content-Type':'application/octet-stream'},body:file,
            }))
            setSelected(null)
          })
        }}>Import Git history</button>
      </div>
      {history===null && <p className="knowledge-muted">No Git bundle is cached for this repository.</p>}
      {history && <>
        <p className="response-meta">{history.branch} · <code>{history.head.slice(0,12)}</code> · {history.commits.length} commits
          {history.limited && ' · recent history only'}</p>
        <label className="knowledge-form">Filter commit paths<input aria-label="Filter commit paths" value={filter}
          onChange={(event) => setFilter(event.target.value)} /></label>
        <ul className="repo-list">{history.commits.filter((item) => !filter || item.files.some((entry) =>
          entry.path.toLowerCase().includes(filter.toLowerCase()))).map((item) => <li key={item.sha}>
          <button type="button" className="knowledge-link" disabled={busy} onClick={() => void perform(async () => {
            setSelected(await knowledge<Commit>(`${base}/history/${item.sha}`))
          })}><code>{item.sha.slice(0,12)}</code> {item.title}</button><small>{item.author} · {item.date}</small>
        </li>)}</ul>
        {selected && <section aria-label="Imported commit">
          <h3>{selected.title}</h3><p><code>{selected.sha}</code></p>
          <p className="response-meta">Parents · {selected.parents.join(', ') || 'root commit'}</p>
          <ul className="repo-list">{selected.files.map((entry) => <li key={entry.path}>
            <code>{entry.path}</code> <small>{entry.added===null ? 'Binary or unavailable' : `+${entry.added} / -${entry.removed}`}</small>
          </li>)}</ul>
          {selected.patch ? <pre tabIndex={0} className="meeting-source" aria-label="Git commit patch">{selected.patch}</pre> :
            <p className="knowledge-muted">Patch status · {selected.patch_status}</p>}
        </section>}
      </>}
    </details>
    {remote && <details>
      <summary>Public GitHub detail</summary>
      <p className="knowledge-muted">Loading cached detail is local. Refresh contacts the configured public repository.</p>
      <div className="knowledge-form">
        <label>Item type<select aria-label="GitHub item type" value={kind} onChange={(event) => {
          setKind(event.target.value==='issue' ? 'issue' : 'pull'); setDetail(null)
        }}><option value="pull">Pull request</option><option value="issue">Issue</option></select></label>
        <label>Item number<input aria-label="GitHub item number" type="number" min={1} max={1000000000} value={number}
          onChange={(event) => {setNumber(event.target.value); setDetail(null)}} /></label>
        <div className="knowledge-actions">{(['GET','POST'] as const).map((method) =>
          <button type="button" key={method} className="button button-outline" disabled={busy || !/^[1-9][0-9]{0,8}$/.test(number)}
            onClick={() => void perform(async () => {
              setDetail(await knowledge<Detail|null>(`${base}/public/${kind}/${number}`,{method}))
            })}>{method==='GET' ? 'Open cached detail' : 'Refresh from GitHub'}</button>)}</div>
      </div>
      {detail && <article>
        <h3>#{detail.number} {detail.title}</h3>
        <p className="response-meta">{detail.state} · cached {detail.fetched_at}{detail.limited && ' · some results bounded'}</p>
        <pre className="meeting-source">{detail.body}</pre>
        {detail.head_sha && <p>Base <code>{detail.base_sha?.slice(0,12)}</code> · head <code>{detail.head_sha.slice(0,12)}</code></p>}
        {detail.files.map((entry) => <details key={entry.path}><summary>{entry.path} · +{entry.additions} / -{entry.deletions}</summary>
          {entry.patch ? <pre className="meeting-source">{entry.patch}</pre> : <p>Patch unavailable.</p>}</details>)}
        {!!detail.reviews.length && <h3>Reviews</h3>}
        {detail.reviews.map((item,index) => <blockquote key={index}><strong>{item.author} · {item.state}</strong><p>{item.body}</p></blockquote>)}
        {!!detail.comments.length && <h3>Discussion</h3>}
        {detail.comments.map((item,index) => <blockquote key={index}><strong>{item.author}</strong><p>{item.body}</p></blockquote>)}
        {!!detail.inline_comments.length && <h3>Review comments</h3>}
        {detail.inline_comments.map((item,index) => <blockquote key={index}><strong>{item.author} · {item.path}</strong><p>{item.body}</p></blockquote>)}
      </article>}
    </details>}
    {busy && <p role="status">Reading development history…</p>}
    {error && <p role="alert" className="knowledge-error">{error}</p>}
  </section>
}
