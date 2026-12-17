import { useEffect, useState } from 'react'
import { knowledge } from '../knowledge/client'

type Metrics = { cases: number; rawCorrect: number; validatedCorrect: number; macroF1: number }
type AdapterReport = {
  base: string; revision: string; rank: number; trainableParameters: number; optimizerSteps: number
  trainSeconds: number; peakWorkingSetBytes: number; parametersChanged: number; activation: string
  validationBefore: number; validationAfter: number
  metrics: Record<string, { cases: number; json: number; complete: number }>
  examples: { id: string; base: string; adapter: string }[]
}
type Registry = {
  ready: boolean
  adapter: AdapterReport | null
  manifest: { version: string; framework: string; architecture: number[]; parameters: number;
    trainingExamples: number; optimizerSteps: number; elapsedSeconds: number; bytes: number;
    peakWorkingSetBytes: number; loss: number[]; activation: string; evaluations: Record<string, Metrics> } | null
  cases: { id: string; title: string }[]
}
type Advice = { state: string; instruction: string; candidates: string[]; proposal: string; recommendation: string;
  validation: 'eligible' | 'denied' | 'low_confidence'; latency_ms: number;
  scores: { action: string; score: number; eligible: boolean }[] }

export function NeuralPolicyLab() {
  const [registry, setRegistry] = useState<Registry>()
  const [selected, setSelected] = useState('')
  const [advice, setAdvice] = useState<Advice>()
  const [sample, setSample] = useState(0)
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const request = new AbortController()
    void knowledge<Registry>('neural-policy/status', { signal: request.signal }).then(data => {
      setRegistry(data)
      setSelected(data.cases[0]?.id ?? '')
    }, (error: Error) => {
      if (!request.signal.aborted) setFailure(error.message)
    })
    return () => request.abort()
  }, [])

  async function inspect() {
    setBusy(true)
    setFailure('')
    setAdvice(undefined)
    try {
      setAdvice(await knowledge<Advice>('neural-policy/scenario/' + encodeURIComponent(selected)))
    } catch (error) {
      setFailure((error as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const model = registry?.manifest
  const adapter = registry?.adapter
  const example = adapter?.examples[sample]
  return <details className="agent-capability engine-training-panel">
    <summary>Neural evidence-policy training</summary>
    {failure && <p role="alert">{failure}</p>}
    {!model && <p role="status">{registry || failure ? 'Neural registry unavailable.' : 'Checking the local neural registry…'}</p>}
    {model && <>
      <p>{model.version} · {model.framework} · {model.activation}</p>
      <dl className="engine-training-readings">
        <div><dt>Architecture</dt><dd>{model.architecture.join(' × ')}</dd></div>
        <div><dt>Parameters</dt><dd>{model.parameters}</dd></div>
        <div><dt>Training states</dt><dd>{model.trainingExamples}</dd></div>
        <div><dt>Optimizer steps</dt><dd>{model.optimizerSteps}</dd></div>
        <div><dt>Elapsed training</dt><dd>{model.elapsedSeconds.toFixed(2)} s</dd></div>
        <div><dt>Artifact size</dt><dd>{model.bytes.toLocaleString()} bytes</dd></div>
        <div><dt>Peak process working set</dt><dd>{(model.peakWorkingSetBytes / 2 ** 20).toFixed(2)} MiB</dd></div>
        <div><dt>Training loss</dt><dd>{model.loss[0]?.toFixed(3)} → {model.loss.at(-1)?.toFixed(3)}</dd></div>
      </dl>
      <ul>{Object.entries(model.evaluations).map(([name, result]) =>
        <li key={name}>{name} · {result.rawCorrect}/{result.cases} frozen states</li>)}</ul>
      <label className="engine-training-input">Synthetic evidence case <select value={selected} disabled={busy}
        onChange={event => { setSelected(event.target.value); setAdvice(undefined) }}>
        {registry?.cases.map(item => <option key={item.id} value={item.id}>{item.title}</option>)}
      </select></label>
      <button className="button button-outline" type="button" disabled={busy || !selected}
        onClick={() => void inspect()}>Score synthetic next action</button>
    </>}
    {advice && <div role="status">
      <p>{advice.instruction}</p>
      <p>Proposed {advice.proposal} · server {advice.validation.replace('_', ' ')} · recommendation {advice.recommendation} · {advice.latency_ms.toFixed(2)} ms</p>
      <ol>{advice.candidates.map((name, index) => <li key={index}>{name}</li>)}</ol>
      <ul className="engine-training-actions">{advice.scores.map(row => <li key={row.action}>{row.action} · {(row.score * 100).toFixed(1)}% · {row.eligible ? 'eligible' : 'ineligible'}</li>)}</ul>
    </div>}
    {adapter && <details className="agent-capability engine-training-panel">
      <summary>SmolLM2 planning adapter evidence</summary>
      <p>{adapter.base} · {adapter.revision.slice(0, 12)} · rank {adapter.rank} · {adapter.activation}</p>
      <dl className="engine-training-readings">
        <div><dt>Trainable parameters</dt><dd>{adapter.trainableParameters.toLocaleString()}</dd></div>
        <div><dt>Parameters changed</dt><dd>{adapter.parametersChanged.toLocaleString()}</dd></div>
        <div><dt>Optimizer steps</dt><dd>{adapter.optimizerSteps}</dd></div>
        <div><dt>CPU training</dt><dd>{adapter.trainSeconds.toFixed(1)} s</dd></div>
        <div><dt>Peak working set</dt><dd>{(adapter.peakWorkingSetBytes / 2 ** 20).toFixed(0)} MiB</dd></div>
        <div><dt>Validation loss</dt><dd>{adapter.validationBefore.toFixed(3)} → {adapter.validationAfter.toFixed(3)}</dd></div>
      </dl>
      <ul>{Object.entries(adapter.metrics).map(([name, result]) =>
        <li key={name}>{name.replaceAll('_', ' ')} · {result.complete}/{result.cases} exact · {result.json} JSON outputs</li>)}</ul>
      <label>Recorded output pair <select value={sample} onChange={event => setSample(Number(event.target.value))}>
        {adapter.examples.map((row, index) => <option key={row.id} value={index}>{row.id}</option>)}
      </select></label>
      {example && <>
        <p>Base model with the same structured prompt</p>
        <pre className="engine-research-output">{example.base}</pre>
        <p>Saved adapter</p>
        <pre className="engine-research-output">{example.adapter}</pre>
      </>}
    </details>}
  </details>
}
