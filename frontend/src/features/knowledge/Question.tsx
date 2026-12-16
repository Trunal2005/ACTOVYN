import { useEffect, useRef, useState } from 'react'
import { BookOpen, Search, Send, X } from 'lucide-react'
import { formatLocation, jsonRequest, knowledge, scoped, type Collection, type Evidence, type Result, type Source, type Strategy } from './client'

function HighlightedExcerpt({ excerpt, quote }: { excerpt: string; quote?: string }) {
  if (!quote) return <>{excerpt}</>
  const text = excerpt.trim().replace(/\s+/g, ' ')
  const start = text.indexOf(quote)
  if (start < 0) return <>{excerpt}</>
  return <>{text.slice(0, start)}<mark>{quote}</mark>{text.slice(start + quote.length)}</>
}

export function Question({ collection, sources, selected, changeSelection }: {
  collection: Collection
  sources: Source[]
  selected: string[]
  changeSelection: (ids: string[]) => void
}) {
  const [query, setQuery] = useState('')
  const [strategy, setStrategy] = useState<Strategy>('auto')
  const [busy, setBusy] = useState<'search' | 'ask' | null>(null)
  const [error, setError] = useState('')
  const [result, setResult] = useState<Result | null>(null)
  const [inspected, setInspected] = useState<{ evidence: Evidence; quote?: string } | null>(null)
  const controller = useRef<AbortController | null>(null)
  useEffect(() => () => controller.current?.abort(), [])
  const effective = selected.length ? selected : sources.filter((source) => source.current && source.chunk_count > 0).map((source) => source.id)

  async function run(action: 'search' | 'ask') {
    const request = new AbortController()
    controller.current = request
    setBusy(action)
    setError('')
    setResult(null)
    setInspected(null)
    try {
      const answer = await knowledge<Result>(`knowledge/${action}`, {
        ...jsonRequest('POST', { collection_id: collection.id, source_ids: selected, query, strategy }),
        signal: AbortSignal.any([request.signal, AbortSignal.timeout(105_000)]),
      })
      if (!request.signal.aborted) setResult(answer)
    } catch (failure) {
      if (!request.signal.aborted) setError(failure instanceof Error ? failure.message : 'Knowledge request failed.')
    } finally {
      if (!request.signal.aborted) setBusy(null)
    }
  }

  async function inspect(item: Evidence, quote?: string) {
    try {
      const evidence = await knowledge<Evidence>(scoped(`knowledge/evidence/${item.evidence_id}`, collection.id))
      setInspected({ evidence, quote })
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Evidence is no longer available.')
    }
  }

  const references = result?.citations?.map((item) => ({ ...item, preview: item.quote })) ??
    result?.evidence?.map((entry) => ({ evidence: entry, preview: entry.excerpt.slice(0, 220), quote: undefined })) ?? []
  const inspectionSource = inspected && document.getElementById(`knowledge-source-${inspected.evidence.source_id}`)

  return <section className="workspace-surface knowledge-card" data-vyn-guide="knowledge-question" data-vyn-reserved>
    <div className="section-heading"><BookOpen size={18} /><h2>Ask your knowledge</h2></div>
    <p className="knowledge-context">{collection.name} · {selected.length ? `${selected.length} selected ${selected.length === 1 ? 'source' : 'sources'}` : `All current sources (${effective.length} loaded)`}
      {selected.length > 0 && <button type="button" className="knowledge-link" onClick={() => changeSelection([])}>Clear source selection</button>}</p>
    <form className="knowledge-form" onSubmit={(event) => { event.preventDefault(); void run('ask') }}>
      <label>Question or search phrase<textarea rows={3} maxLength={650} value={query} placeholder="What do the selected sources say about the deadline?"
        onChange={(event) => setQuery(event.target.value)} /></label>
      <div className="knowledge-actions">
        <label>Retrieval <select value={strategy} onChange={(event) => setStrategy(event.target.value as Strategy)}>
          <option value="auto">Automatic</option><option value="hybrid">Hybrid</option><option value="keyword">Keyword</option><option value="semantic">Semantic</option>
        </select></label>
        <button type="button" className="button button-outline" disabled={!!busy || query.trim().length < 2}
          onClick={() => void run('search')}><Search size={15} /> Search evidence</button>
        <button type="submit" className="button button-primary" disabled={!!busy || query.trim().length < 2}><Send size={15} /> Ask locally</button>
      </div>
    </form>
    {busy && <p className="knowledge-notice" role="status">{busy === 'ask' ? 'Retrieving passages and checking local model citations…' : 'Searching the selected collection…'}</p>}
    {error && <p className="knowledge-error" role="alert">{error}</p>}
    {result && <div className="knowledge-answer" aria-live="polite">
      <small>{result.status?.replaceAll('_', ' ') ?? 'Search results'} · {result.strategy} · {result.retrieval_ms + (result.generation_ms ?? 0)} ms</small>
      {result.answer && <p className="knowledge-answer-text">{result.answer}</p>}
      {!references.length && !result.answer && <p>No matching evidence in this scope.</p>}
      {result.warning && <p className="knowledge-notice">{result.warning}</p>}
      {result.context_shortened && <p className="knowledge-notice">Passages were bounded to fit the local model’s context.</p>}
      <ol className="evidence-list">{references.map(({ evidence, preview, quote }, index) => <li key={`${evidence.evidence_id}-${index}`}>
        <button type="button" className="knowledge-link" onClick={() => void inspect(evidence, quote)}>
          [{index + 1}] {evidence.display_name} · v{evidence.source_version} · {formatLocation(evidence.location)}
        </button><blockquote>{preview}</blockquote>
      </li>)}</ol>
    </div>}
    {inspected && <aside className="evidence-inspector" aria-label="Evidence inspector">
      <header><strong>{inspected.evidence.display_name} · v{inspected.evidence.source_version}</strong><button type="button" className="icon-button quiet" aria-label="Close evidence inspector" onClick={() => setInspected(null)}><X size={17} /></button></header>
      <p>{formatLocation(inspected.evidence.location)} · {inspected.evidence.extraction_method}</p>
      <blockquote><HighlightedExcerpt excerpt={inspected.evidence.excerpt} quote={inspected.quote} /></blockquote>
      <small>Excerpt SHA-256 <code>{inspected.evidence.content_hash}</code></small>
      {inspectionSource && <button type="button" className="knowledge-link" onClick={() => inspectionSource.focus()}>Focus source in library</button>}
    </aside>}
  </section>
}
