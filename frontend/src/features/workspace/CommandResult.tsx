import { useCommands } from '../../services/commands'

export function CommandResult({ compact = false }: { compact?: boolean }) {
  const { run, error, busy, phase, clear } = useCommands()
  if (!run && !error && !busy) return null
  return <section className={`command-result ${compact ? 'command-result-compact' : 'workspace-surface'}`}
    aria-labelledby={compact ? 'guide-response-heading' : 'response-heading'}>
    <div className="section-heading">
      <h2 id={compact ? 'guide-response-heading' : 'response-heading'}>Local response</h2>
      {!busy && <button className="button button-outline" type="button" onClick={clear}>Clear response</button>}
    </div>
    <div aria-live="polite" aria-busy={busy}>
      {busy && <p role="status">{phase === 'accepted' ? 'Connecting to the local model…' : 'Running on this device…'}</p>}
      {error && <p className="command-error" role="alert">{error}</p>}
      {run?.status === 'cancelled' && <p>The local run was cancelled.</p>}
      {run?.text && <p className="command-output">{run.text}</p>}
      {run?.extraction && <>
        <p className="result-caption">Action items from the supplied text</p>
        {run.extraction.items.length === 0 ? <p>No action items identified.</p> : <ul className="result-items">
          {run.extraction.items.map((item, index) => <li key={index}>
            <strong>{item.task}</strong>
            <span>{item.owner ?? 'Owner unspecified'} · {item.deadline ?? 'Deadline unspecified'}</span>
            <blockquote>{item.evidence}</blockquote>
          </li>)}
        </ul>}
      </>}
      {run?.tool && <><p className="result-caption">Deterministic result · {run.tool.tool.replaceAll('_', ' ')}</p>
        <dl>{Object.entries(run.tool.values).map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value}</dd></div>)}</dl></>}
      {run?.status === 'completed' && <p className="response-meta">{run.model}
        {run.metrics?.total_ms != null && ` · ${(run.metrics.total_ms / 1000).toFixed(2)} s`}</p>}
    </div>
  </section>
}
