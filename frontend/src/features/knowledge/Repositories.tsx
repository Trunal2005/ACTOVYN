import { useEffect, useRef, useState } from 'react'
import { GitBranch, Network, Upload } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import { jsonRequest, knowledge, type Evidence, type Result } from './client'
import { RepositoryHistory } from './RepositoryHistory'
import './knowledge.css'
import './repositories.css'

type Repository = { id: string; name: string; remote: string | null }
type Snapshot = { id: string; commit_sha: string | null; fingerprint: string; truncated: boolean }
type Symbol = { path: string; line: number; name: string; kind: string }
type Edge = { source: string; target: string; line: number; statement: string }
type Graph = { files: { path: string; digest: string }[]; symbols: Symbol[]; edges: Edge[]; unresolved: Edge[]; parse_errors: string[]; cycles?: string[][] }
type SourceFile = { path: string; content: string; digest: string }
type Metadata = { issues: { number: number; title: string; state: string }[]; pulls: { number: number; title: string; state: string }[]; commits: { sha: string; title: string }[] }
type Comparison = { changes:{path:string;status:'added'|'removed'|'modified'}[]; patch:string[] | null;
  patch_truncated:boolean; snapshot_partial:boolean }
const suffix = /\.(py|jsx?|tsx?|md|toml|json|ya?ml|txt|css)$/i
const hidden = /(^|\/)(\.[^/]+|node_modules|dist|build|vendor|coverage|data|test-output|venv|__pycache__)(\/|$)/i
const sensitive = /(^|[\/._-])(secret\w*|credentials?|private[_-]?key|token|id_rsa|id_ed25519)([\/._-]|$)/i

export function Repositories({ architecture = false, embedded = false }: { architecture?: boolean; embedded?: boolean }) {
  const [params] = useSearchParams()
  const preferredSnapshot = architecture ? params.get('snapshot') : null
  const [repos, setRepos] = useState<Repository[]>([])
  const [id, setId] = useState((architecture ? params.get('repo') : null) ?? '')
  const [snapshots, setSnapshots] = useState<Snapshot[]>([])
  const [snapshot, setSnapshot] = useState('')
  const [compareBase,setCompareBase] = useState('')
  const [comparison,setComparison] = useState<{scope:string;base:string;data:Comparison} | null>(null)
  const activeComparison = comparison?.scope===`repositories/${id}/${snapshot}` && comparison.base===compareBase ? comparison.data : null
  const [graph, setGraph] = useState<Graph | null>(null)
  const [source, setSource] = useState<SourceFile | null>(null)
  const [line, highlight] = useState(0)
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState('')
  const [found, setFound] = useState<{ symbols: Symbol[]; evidence: Evidence[]; strategy: string } | null>(null)
  const [answer, setAnswer] = useState<Result | null>(null)
  const [url, setUrl] = useState('')
  const [metadata, setMetadata] = useState<Metadata | null>(null)
  const [issueQuery, setIssueQuery] = useState('')
  const [ref, setRef] = useState('')
  const [busy, setBusy] = useState('')
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const directory = useRef<HTMLInputElement>(null)
  const repo = repos.find((item) => item.id === id)
  const scope = `repositories/${id}/${snapshot}`
  const visibleEdges = graph?.edges.filter(({ source: origin, target }) => `${origin} ${target}`.toLowerCase().includes(filter.toLowerCase())) ?? []

  function loadRepos() {
    return knowledge<Repository[]>('repositories').then((items) => { setRepos(items); setId((old) => items.some((item) => item.id === old) ? old : items[0]?.id ?? '') })
  }

  function loadSnapshots(repoId: string, preferred: string) {
    return knowledge<Snapshot[]>(`repositories/${repoId}/snapshots`).then((items) => { setSnapshots(items); setSnapshot(preferred || items[0]?.id || '') })
  }

  useEffect(() => { void loadRepos().catch((e: Error) => setError(e.message)) }, [])
  useEffect(() => { directory.current?.setAttribute('webkitdirectory', '') }, [architecture, embedded])
  useEffect(() => {
    const controller = new AbortController()
    setSnapshots([]); setSnapshot('')
    if (id) void knowledge<Snapshot[]>(`repositories/${id}/snapshots`, { signal: controller.signal }).then((items) => {
      setSnapshots(items); setSnapshot(items.find((item) => item.id === preferredSnapshot)?.id ?? items[0]?.id ?? '')
    }, (e: Error) => { if (!controller.signal.aborted) setError(e.message) })
    return () => controller.abort()
  }, [id, preferredSnapshot])
  useEffect(() => {
    const controller = new AbortController()
    setGraph(null); setSource(null); setFound(null); setAnswer(null)
    if (id && snapshot) void knowledge<Graph>(`${scope}/graph`, { signal: controller.signal }).then(setGraph, (e: Error) => {
      if (!controller.signal.aborted) setError(e.message)
    })
    return () => controller.abort()
  }, [id, snapshot, scope])

  useEffect(() => {
    setMetadata(null); setIssueQuery('')
    if (!repo?.remote) return
    const controller = new AbortController()
    void knowledge<Metadata>(`repositories/${repo.id}/metadata`, { signal: controller.signal }).then(setMetadata, () => {})
    return () => controller.abort()
  }, [repo?.id, repo?.remote])

  useEffect(() => {
    if (source && line) document.getElementById(`repo-line-${line}`)?.scrollIntoView({ block: 'nearest' })
  }, [source, line])

  async function run(label: string, operation: () => Promise<void>) {
    setBusy(label); setError(''); setNotice('')
    try { await operation() } catch (e) { setError(e instanceof Error ? e.message : 'Repository action failed.') }
    finally { setBusy('') }
  }

  async function upload(refresh: boolean, online: boolean) {
    await run('Reading and indexing selected source files…', async () => {
      const files: Record<string,string> = Object.create(null) as Record<string,string>
      const selected = Array.from(directory.current?.files ?? [])
      let bytes = 0
      if (!online) {
        const decoder = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true })
        for (const file of selected) {
          const path = file.webkitRelativePath.split('/').slice(1).join('/')
          if (!path || !suffix.test(path) || hidden.test(path) || sensitive.test(path) || file.size > 96 * 1024) continue
          if (Object.keys(files).length >= 180 || bytes + file.size > 4 * 1024 * 1024) break
          try { files[path] = decoder.decode(await file.arrayBuffer()); bytes += file.size } catch { continue }
        }
      }
      const origin = refresh ? repo?.remote ?? url : url
      const name = refresh ? repo?.name : online ? origin.split('/').filter(Boolean).at(-1) : selected[0]?.webkitRelativePath.split('/')[0]
      if (!name) throw new Error('Choose a source directory or enter its public GitHub URL.')
      const request = online ? { name, url: origin, ref: ref || undefined } : { name, files }
      const result = await knowledge<{ id: string; snapshot: string; unchanged: boolean; files: number; truncated?: boolean; reused_parser_files?: number; reused_vectors?: number }>(
        `repositories${refresh ? `?repo=${id}` : ''}`, jsonRequest('POST', request))
      await loadRepos()
      setId(result.id)
      await loadSnapshots(result.id, result.snapshot)
      setNotice(result.unchanged ? 'This snapshot already exists.' : `${result.files} files indexed.${refresh ? ` Reused ${result.reused_parser_files ?? 0} parsed files and ${result.reused_vectors ?? 0} vectors.` : ''}${result.truncated ? ' Some source files were excluded or outside the import limits.' : ''}`)
    })
  }

  async function open(path: string, start = 1, end = start, quote?: string) {
    const file = await knowledge<SourceFile>(`${scope}/source?${new URLSearchParams({path})}`)
    const match = quote ? file.content.split('\n').slice(start-1,end).findIndex((value) => value.trim().replace(/\s+/g,' ').includes(quote)) : -1
    setSource(file); highlight(match < 0 ? start : start + match)
  }

  async function compare(path?:string) {
    if (!compareBase || compareBase===snapshot) return
    const options = new URLSearchParams({base:compareBase})
    if (path) options.set('path',path)
    const data = await knowledge<Comparison>(`${scope}/compare?${options}`)
    setComparison({scope,base:compareBase,data})
  }

  return <div className="knowledge-page" data-vyn-reserved data-vyn-guide={architecture ? 'architecture' : 'github'}>
    <header className="page-heading"><h1>{architecture ? 'Architecture Analyzer' : embedded ? 'Repository context' : 'GitHub Intelligence'}</h1>
      <p>{architecture ? 'Trace Python and frontend imports to the lines that declare each dependency.' : 'Explore source, symbols, and evidence from a stored repository snapshot.'}</p></header>
    {!architecture && !embedded && <details className="workspace-surface knowledge-card collection-card" open={!repos.length}>
      <summary>Import or refresh a repository</summary>
      <div className="knowledge-form">
        <label>Choose local source directory<input ref={directory} type="file" multiple disabled={!!busy} /></label>
        <div className="knowledge-actions"><button className="button button-primary" disabled={!!busy} onClick={() => void upload(false,false)}><Upload size={15} /> Import local</button>
          {repo && !repo.remote && <button className="button button-outline" disabled={!!busy} onClick={() => void upload(true,false)}>Refresh from selected directory</button>}</div>
        <details className="repo-public-source" open={repo?.remote ? true : undefined}>
          <summary>Public GitHub source</summary>
          <div className="knowledge-form">
            <label>Public GitHub URL<input type="url" placeholder="https://github.com/owner/repository" value={url} onChange={(e) => setUrl(e.target.value)} /></label>
            <label>Branch, tag or commit (optional)<input value={ref} onChange={(e) => setRef(e.target.value)} /></label>
            <div className="knowledge-actions"><button className="button button-outline" disabled={!!busy || !url} onClick={() => void upload(false,true)}>Import public repository</button>
              {repo?.remote && <button className="button button-outline" disabled={!!busy} onClick={() => void upload(true,true)}>Refresh from GitHub</button>}</div>
          </div>
        </details>
      </div>
    </details>}
    <div className="repo-scope knowledge-form knowledge-scope">
      <label>Repository<select aria-label="Repository" value={id} onChange={(e) => setId(e.target.value)} disabled={!!busy}><option value="">Choose a repository</option>{repos.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
      <label>Snapshot<select aria-label="Snapshot" value={snapshot} onChange={(e) => setSnapshot(e.target.value)} disabled={!!busy}>{snapshots.map((item) => <option key={item.id} value={item.id}>{(item.commit_sha ?? item.fingerprint).slice(0,12)}{item.truncated ? ' · partial import' : ''}</option>)}</select></label>
    </div>
    {busy && <p role="status" className="knowledge-notice">{busy}</p>}
    {notice && <p role="status" className="knowledge-notice">{notice}</p>}
    {error && <p role="alert" className="knowledge-error">{error}</p>}
    {!id && <p className="knowledge-muted">{architecture ? 'Select an imported repository to trace its dependencies.' : 'Import a repository to browse its files and symbols.'}</p>}
    {!architecture && !embedded && id && <RepositoryHistory key={id} repo={id} remote={repo?.remote ?? null} />}
    {!architecture && !embedded && snapshot && snapshots.length>1 && <details className="workspace-surface knowledge-card repo-comparison">
      <summary>Compare saved versions</summary>
      <form className="knowledge-form" onSubmit={(event) => { event.preventDefault(); void run('Comparing versions…',() => compare()) }}>
        <label>Comparison version<select aria-label="Comparison version" value={compareBase===snapshot ? '' : compareBase} onChange={(event) => setCompareBase(event.target.value)}>
          <option value="">Select a saved version</option>
          {snapshots.filter((item) => item.id!==snapshot).map((item) => <option key={item.id} value={item.id}>
            {(item.commit_sha ?? item.fingerprint).slice(0,12)}{item.truncated ? ' · partial import' : ''}
          </option>)}
        </select></label>
        <button className="button button-outline" disabled={!!busy || !compareBase || compareBase===snapshot}>Compare versions</button>
      </form>
      {activeComparison && <>
        {activeComparison.snapshot_partial && <p className="knowledge-notice">A version is partial. Some changed paths may be outside the stored files.</p>}
        <p className="knowledge-muted">{activeComparison.changes.length} changed paths in the stored versions</p>
        <ul className="repo-list">{activeComparison.changes.map((item) => <li key={item.path}>
          <button type="button" className="knowledge-link" disabled={!!busy} onClick={() => void run('Opening version diff…',() => compare(item.path))}>{item.path}</button>
          <small>{item.status}</small>
        </li>)}</ul>
        {activeComparison.patch && <pre aria-label="Snapshot diff" tabIndex={0} className="meeting-source">{activeComparison.patch.join('\n')}</pre>}
        {activeComparison.patch_truncated && <p className="knowledge-notice">This file exceeds the inline diff limit. Inspect the saved source versions for more detail.</p>}
      </>}
    </details>}
    {graph && <div className="knowledge-grid repo-grid">
      <section className="workspace-surface knowledge-card">
        <div className="section-heading">{architecture ? <Network size={17} /> : <GitBranch size={17} />}<h2>{architecture ? 'Dependencies' : 'Source files'}</h2></div>
        <label className="knowledge-form">{architecture ? 'Filter dependencies' : 'Filter files'}<input value={filter} onChange={(e) => setFilter(e.target.value)} /></label>
        {architecture ? <><p className="knowledge-muted">{graph.edges.length} resolved internal imports · {graph.unresolved.length} unresolved or external · {graph.parse_errors.length} parser errors</p>
          {graph.cycles && graph.cycles.length > 0 && <details className="knowledge-notice"><summary>{graph.cycles.length} cyclic groups</summary><ul>{graph.cycles.map((group) => <li key={group.join(',')}>{group.join(' · ')}</li>)}</ul></details>}
          <ul className="repo-list">{visibleEdges.map((edge,index) => <li key={index}><button className="knowledge-link repo-edge" onClick={() => void run('Opening dependency evidence…',() => open(edge.source,edge.line))}>
            <span>{edge.source}</span><span aria-hidden>→</span><span>{edge.target}</span></button><small>Line {edge.line} · {edge.statement}</small></li>)}</ul>
          {!visibleEdges.length && <p className="knowledge-muted">No resolved internal imports in this view.</p>}</> : <>
          <ul className="repo-list">{graph.files.filter(({path}) => path.toLowerCase().includes(filter.toLowerCase())).map(({path}) => <li key={path}><button className="knowledge-link" onClick={() => void run('Opening source…',() => open(path))}>{path}</button></li>)}</ul>
          {!embedded && <div className="knowledge-actions"><button className="button button-outline" disabled={!!busy} onClick={() => void run('Embedding the next local batch…',async () => {
            const result = await knowledge<{indexed:number}>(`${scope}/embed`,{method:'POST'}); setNotice(`${result.indexed} passages embedded in this batch.`)
          })}>Embed next batch</button>
            <button className="knowledge-link" disabled={!!busy} onClick={() => { if (window.confirm(`Delete managed snapshots of ${repo?.name}?`)) void run('Deleting snapshots…',async () => {
              await knowledge(`repositories/${id}?confirm=${id}`,{method:'DELETE'}); await loadRepos()
            }) }}>Delete repository</button></div>}</>}
      </section>
      <section className="workspace-surface knowledge-card">
        {!architecture && <form className="knowledge-form" onSubmit={(e) => { e.preventDefault(); void run('Asking the local model…',async () => {
          setFound(null); setAnswer(await knowledge<Result>(`${scope}/ask`,jsonRequest('POST',{query})))
        }) }}>
          <label>Symbol or repository question<textarea aria-label="Symbol or repository question" rows={2} maxLength={550} value={query} onChange={(e) => setQuery(e.target.value)} /></label>
          <div className="knowledge-actions"><button type="button" className="button button-outline" disabled={!!busy || query.trim().length < 2} onClick={() => void run('Searching the snapshot…',async () => {
            setAnswer(null); setFound(await knowledge(`${scope}/search`,jsonRequest('POST',{query})))
          })}>Search snapshot</button><button className="button button-primary" disabled={!!busy || query.trim().length < 2}>Ask locally</button></div>
        </form>}
        {found && <div className="knowledge-answer"><small>{found.strategy} · {found.symbols.length} symbol matches</small><ul className="repo-list">{found.symbols.map((item) => <li key={`${item.path}:${item.line}`}><button className="knowledge-link" onClick={() => void run('Opening symbol…',() => open(item.path,item.line))}>{item.name} · {item.path}:{item.line}</button></li>)}
          {found.evidence.map((item) => <li key={item.evidence_id}><button className="knowledge-link" onClick={() => void run('Opening evidence…',() => open(item.display_name,Number(item.location.line)))}>{item.display_name}:{item.location.line}</button></li>)}</ul></div>}
        {answer && <div className="knowledge-answer"><p className="knowledge-answer-text">{answer.answer}</p><ul className="repo-list">{answer.citations?.map(({ evidence }) => <li key={evidence.evidence_id}><button className="knowledge-link" onClick={() => void run('Checking and opening cited lines…',async () => {
          const result = await knowledge<Evidence>(`${scope}/evidence/${evidence.evidence_id}`)
          const citation = answer.citations?.find((item) => item.evidence.evidence_id === result.evidence_id)
          await open(result.display_name,Number(result.location.line),Number(result.location.end_line),citation?.quote)
        })}>{evidence.display_name}:{evidence.location.line}–{evidence.location.end_line}</button></li>)}</ul></div>}
        {source ? <div className="repo-source"><h2>{source.path}</h2><pre aria-label="Snapshot source">{source.content.split('\n').slice(0,4000).map((value,index) => <span id={`repo-line-${index+1}`} key={index} className={line === index+1 ? 'repo-line-active' : ''}><b>{index+1}</b>{value}</span>)}</pre></div> : architecture && <p className="knowledge-muted">Select a dependency to open its declaration.</p>}
      </section>
    </div>}
    {repo?.remote && !architecture && !embedded && <details className="workspace-surface knowledge-card repo-source">
      <summary>Cached public activity</summary>
      <p className="knowledge-muted">Read recent commits, pull requests and issues offline after syncing public metadata.</p>
      <div className="knowledge-form">
        <label>Find similar issue titles<input value={issueQuery} onChange={(e) => setIssueQuery(e.target.value)} /></label>
        <div className="knowledge-actions"><button className="button button-outline" disabled={!!busy} onClick={() => void run('Searching cached issues…', async () => {
          setMetadata(await knowledge(`repositories/${id}/metadata?${new URLSearchParams({similar:issueQuery})}`))
        })}>Search cached issues</button><button className="button button-outline" disabled={!!busy} onClick={() => void run('Syncing public GitHub metadata…', async () => {
          setMetadata(await knowledge(`repositories/${id}/sync`,{method:'POST'})); setIssueQuery('')
        })}>Sync from GitHub</button></div>
      </div>
      {metadata && <ul className="repo-list">{metadata.commits.map((item) => <li key={item.sha}>Commit {item.sha.slice(0,8)} · {item.title}</li>)}
        {metadata.pulls.map((item) => <li key={`pr-${item.number}`}>PR #{item.number} · {item.state} · {item.title}</li>)}
        {metadata.issues.map((item) => <li key={`issue-${item.number}`}>Issue #{item.number} · {item.state} · {item.title}</li>)}</ul>}
    </details>}
  </div>
}
