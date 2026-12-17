import { useEffect, useState, type FormEvent } from 'react'
import { jsonRequest, knowledge } from '../knowledge/client'

type Ranking = {slot:number; score:number; features:Record<string,number>}
type Report = {mode:string; validation:string; rankings:Ranking[]}
type PlanningFit={steps:number; cases:number; compact_exact:number; spaced_exact:number; required_exact:number}
type Status = {parameters:number; updates:number; train_examples:number; artifact_bytes:number; activation:string; recorded_planning_fit:PlanningFit|null}

export function EvidenceExperimentLab() {
  const [question,setQuestion]=useState('What was the rinse cycle duration in minutes?')
  const [passages,setPassages]=useState('Closeout | The rinse cycle ran for 18 minutes.\nAgenda | The rinse cycle appears on the meeting agenda.')
  const [result,setResult]=useState<Report|null>(null)
  const [error,setError]=useState('')
  const [pending,setPending]=useState(false)
  const [status,setStatus]=useState<Status|null>(null)

  useEffect(()=>{
    const controller=new AbortController()
    void knowledge<Status>('evidence-experiment/status',{signal:controller.signal}).then(setStatus,()=>{})
    return ()=>controller.abort()
  },[])

  async function rank(event:FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setPending(true)
    setError('')
    setResult(null)
    try {
      const candidates=passages.split('\n').filter(line=>line.trim()).map(line=>{
        const separator=line.indexOf('|')
        if (separator<1) throw new Error('Enter a title and passage separated by | on each line.')
        return {title:line.slice(0,separator).trim(),preview:line.slice(separator+1).trim()}
      })
      setResult(await knowledge<Report>('evidence-experiment/rank',jsonRequest('POST',{question,candidates})))
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Ranking unavailable.')
    } finally {
      setPending(false)
    }
  }

  return <details className="agent-capability engine-training-panel" data-testid="part19-evidence-lab"><summary>Part 19 evidence ranking</summary>
    <p>Run the experimental ranker on one to eight synthetic passages. This diagnostic scores the supplied text locally.</p>
    {status && <dl className="engine-training-readings">
      <div><dt>Architecture</dt><dd>9 inputs · 12 hidden units</dd></div>
      <div><dt>Parameters</dt><dd>{status.parameters} · {status.artifact_bytes.toLocaleString()} bytes</dd></div>
      <div><dt>Optimizer updates</dt><dd>{status.updates.toLocaleString()}</dd></div>
      <div><dt>Training examples</dt><dd>{status.train_examples.toLocaleString()}</dd></div>
      <div><dt>Activation</dt><dd>{status.activation}</dd></div>
    </dl>}
    <form className="engine-experiment-form lab-composer" onSubmit={rank}>
      <label>Question<input required maxLength={240} value={question} onChange={event=>setQuestion(event.target.value)} /></label>
      <label>Candidate passages, one Title | Passage per line
        <textarea required rows={4} maxLength={4600} value={passages} onChange={event=>setPassages(event.target.value)} />
      </label>
      <div><button className="button button-outline" type="submit" disabled={pending}>{pending?'Ranking…':'Rank synthetic passages'}</button></div>
    </form>
    {error && <p role="alert">{error}</p>}
    {result && <div className="engine-table engine-experiment-rankings"><table><caption>{result.mode} · {result.validation}</caption>
      <thead><tr><th scope="col">Candidate</th><th scope="col">Score</th><th scope="col">Features</th></tr></thead>
      <tbody>{result.rankings.map(row=><tr key={row.slot}><th scope="row">{row.slot}</th><td>{(row.score*100).toFixed(2)}%</td>
        <td>{Object.entries(row.features).map(([label,value])=>`${label} ${value.toFixed(2)}`).join(' · ')}</td></tr>)}</tbody>
    </table></div>}
    {status?.recorded_planning_fit && <RecordedPlanningFit fit={status.recorded_planning_fit} />}
  </details>
}

function RecordedPlanningFit({fit}:{fit:PlanningFit}) {
  return <section aria-label="Recorded SmolLM2 planning fit">
    <h3>Recorded SmolLM2 planning fit</h3>
    <p>Exact training cases after {fit.steps} updates. Compact {fit.compact_exact}/{fit.cases} · spaced {fit.spaced_exact}/{fit.cases} · full training gate {fit.required_exact}/{fit.cases}.</p>
  </section>
}
