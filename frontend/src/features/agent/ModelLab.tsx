import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { jsonRequest, knowledge } from '../knowledge/client'
import { NeuralPolicyLab } from './NeuralPolicyLab'
import { EvidenceExperimentLab } from './EvidenceExperimentLab'
import { AveLab } from './AveLab'
import { publishModelActivity } from './modelActivity'

type Metrics={accuracy:number;macro_f1:number}
type AdvisoryPlan={outcome:string; workflow:string|null; missing:string[]; registered_steps:string[];
  constraints:string[]; approval_required:boolean; model_calls:number; model_workflow:string|null; elapsed_ms:number}
type Laboratory={
  manifest:{version:string;candidate:string;dataset_rows:number;dataset_sha256:string;size_bytes:number;activation:string}
  splits:Record<string,{rows:number;families:number;languages:Record<string,number>}>
  comparison:{selected:string;test_rows:number;models:Record<string,{fit_ms?:number;test:Metrics}>}
  calibration:{chosen_threshold:number;test_calibrated:{log_loss:number;ece:number};selected_threshold_metrics:{coverage:number;error:number|null};
    risk_coverage:{threshold:number;coverage:number;error:number|null;accepted:number}[]}
  confusion:{labels:string[];counts:number[][]}
  per_class:Record<string,{precision:number;recall:number;support:number}>
  provider_comparisons?:Record<string,Metrics & {model_calls?:number}>
}
export type LocalIntentPrediction={version:string;intent:string;confidence:number;margin:number;abstained:boolean;latency_ms:number;scores:Record<string,number>}
const percent=(value:number)=>`${(value*100).toFixed(1)}%`
const readable=(value:string)=>value.replaceAll('_',' ')

export function ModelLab() {
  const [lab,setLab]=useState<Laboratory|null>(null)
  const [release,setRelease]=useState<'v1'|'v2'>('v1')
  const [initialError,setInitialError]=useState('')
  const [input,setInput]=useState('')
  const [prediction,setPrediction]=useState<LocalIntentPrediction|null>(null)
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState('')
  const [correction,setCorrection]=useState('')
  const [plan,setPlan]=useState<AdvisoryPlan|null>(null)
  const request=useRef<AbortController|null>(null)

  useEffect(()=>{
    const controller=new AbortController()
    void knowledge<Laboratory>(`intent-model/evaluation?release=${release}`,{signal:controller.signal}).then(setLab,(failure:Error)=>{
      if (!controller.signal.aborted) setInitialError(failure.message)
    })
    return ()=>{controller.abort(); request.current?.abort(); publishModelActivity(null)}
  },[release])

  async function test(event:FormEvent) {
    event.preventDefault()
    const controller=new AbortController()
    request.current=controller
    setPrediction(null); setPlan(null); setCorrection(''); setBusy(true); setError(''); publishModelActivity('predicting')
    try {
      const options=jsonRequest('POST',{instruction:input.trim()})
      setPrediction(await knowledge<LocalIntentPrediction>(`intent-model/predict?release=${release}`,{
        ...options,headers:{...options.headers,'X-Actovyn-ML':'1'},signal:controller.signal,
      }))
      publishModelActivity('completed')
    } catch (failure) {
      if (!controller.signal.aborted) {
        setError((failure as Error).message)
        publishModelActivity('failed')
      }
    } finally { setBusy(false) }
  }

  async function previewPlan() {
    const controller=new AbortController()
    request.current=controller
    setPlan(null); setError(''); setBusy(true); publishModelActivity('predicting')
    try {
      const options=jsonRequest('POST',{instruction:input.trim(),analyze_locally:true})
      setPlan(await knowledge<AdvisoryPlan>('planner/propose',{
        ...options,headers:{...options.headers,'X-Actovyn-Agent':'1'},signal:controller.signal,
      }))
      publishModelActivity('completed')
    } catch (failure) {
      if (!controller.signal.aborted) {setError((failure as Error).message); publishModelActivity('failed')}
    } finally {setBusy(false)}
  }

  function downloadCorrection() {
    if (!prediction || !correction) return
    const data={model_version:prediction.version,predicted_intent:prediction.intent,corrected_intent:correction,
      review_status:'unreviewed',confidence:prediction.confidence}
    const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
    const link=document.createElement('a')
    link.href=url; link.download='actovyn-intent-correction.json'; link.click()
    window.setTimeout(()=>URL.revokeObjectURL(url),1000)
  }

  return <section className="workspace-surface agent-panel agent-run" aria-label="Model laboratory">
    <div className="lab-heading"><h2>Model laboratory</h2>
    <label className="knowledge-form">Intent model version<select value={release} disabled={busy} onChange={(event)=>{
      const next=event.target.value==='v2' ? 'v2' : 'v1'
      if (next===release) return
      setRelease(next); setLab(null); setPrediction(null); setPlan(null); setInitialError('')
    }}><option value="v1">AIR v1</option><option value="v2">AIR v2</option></select></label></div>
    {initialError ? <p role="alert">{initialError}</p> : !lab ? <p role="status">Reading the local model registry…</p> : <>
      <p>Version {lab.manifest.version} · {lab.manifest.candidate} · {(lab.manifest.size_bytes/1024).toFixed(0)} KiB</p>
      <p>Hybrid routing is the default. The trained classifier is available for shadow comparison and testing.</p>
      <details className="agent-capability"><summary>Dataset and evaluation details</summary>
        <p>{lab.manifest.dataset_rows} provisional synthetic examples with English, Hinglish, and Hindi prompts.</p>
        <p className="meeting-source">Dataset SHA-256 {lab.manifest.dataset_sha256}</p>
        <ul>{Object.entries(lab.splits).map(([key,row])=><li key={key}>{key} · {row.rows} examples across {row.families} families</li>)}</ul>
        <p>Acceptance threshold {percent(lab.calibration.chosen_threshold)} · frozen coverage {percent(lab.calibration.selected_threshold_metrics.coverage)}</p>
      </details>
      <form className="knowledge-form lab-composer" onSubmit={(event)=>void test(event)} data-vyn-reserved>
        <label>Test an instruction<textarea aria-label="Test an instruction" maxLength={800} value={input}
          onChange={(event)=>{setInput(event.target.value);setPrediction(null);setPlan(null)}} disabled={busy}/></label>
        <div className="agent-controls"><button type="submit" className="button button-primary" disabled={busy||input.trim().length<3}>Predict locally</button>
        {release==='v2' && <button type="button" className="button button-outline" disabled={busy||input.trim().length<3}
          onClick={()=>void previewPlan()}>Preview plan with local Qwen</button>}</div>
      </form>
      {busy && <p role="status">Waiting for the local result…</p>}
      {error && <p role="alert">{error}</p>}
      {plan && <section aria-label="Advisory plan preview" aria-live="polite">
        <h3>{plan.workflow ?? readable(plan.outcome)}</h3>
        <p>{readable(plan.outcome)} · {plan.model_calls} Qwen calls · {plan.elapsed_ms.toFixed(1)} ms</p>
        {plan.model_workflow && <p>Raw Qwen suggestion · {readable(plan.model_workflow)}</p>}
        {plan.missing.length>0 && <p>Required context · {plan.missing.map(readable).join(', ')}</p>}
        {plan.registered_steps.length>0 && <ol>{plan.registered_steps.map((step)=><li key={step}>{step}</li>)}</ol>}
        {plan.constraints.map((constraint)=><p key={constraint}>{constraint}</p>)}
      </section>}
      {prediction && <section aria-label="Local intent prediction" aria-live="polite">
        <h3>{readable(prediction.intent)}</h3>
        <p>{prediction.abstained ? 'Abstained' : 'Above the diagnostic threshold'} · {percent(prediction.confidence)} · {prediction.latency_ms.toFixed(2)} ms</p>
        <ul className="agent-plan">{Object.entries(prediction.scores).sort((a,b)=>b[1]-a[1]).map(([label,score])=>
          <li key={label}><span>{readable(label)}</span><meter min={0} max={1} value={score} aria-label={readable(label)}/><span>{percent(score)}</span></li>)}</ul>
        <details className="agent-capability"><summary>Record a correction for review</summary>
          <p>The downloaded record contains the predicted and corrected labels, model version, and confidence.</p>
          <label>Corrected intent<select value={correction} onChange={(event)=>setCorrection(event.target.value)}>
            <option value="">Choose an intent</option>{Object.keys(prediction.scores).map((label)=><option key={label} value={label}>{readable(label)}</option>)}
          </select></label>
          <button type="button" className="button button-outline" disabled={!correction || correction===prediction.intent}
            onClick={downloadCorrection}>Download unreviewed correction</button>
        </details>
      </section>}
      <div className="engine-table"><table><caption>Frozen evaluation · {lab.comparison.test_rows} examples</caption>
        <thead><tr><th scope="col">Candidate</th><th scope="col">Accuracy</th><th scope="col">Macro F1</th></tr></thead>
        <tbody>{Object.entries(lab.comparison.models).map(([key,row])=><tr key={key}>
          <th scope="row">{key}{key===lab.comparison.selected && ' (selected)'}</th><td>{percent(row.test.accuracy)}</td><td>{row.test.macro_f1.toFixed(3)}</td>
        </tr>)}</tbody></table></div>
      {lab.provider_comparisons && <div className="engine-table"><table><caption>Existing local provider comparisons</caption>
        <thead><tr><th scope="col">Method</th><th scope="col">Accuracy</th><th scope="col">Macro F1</th><th scope="col">Qwen calls</th></tr></thead>
        <tbody>{Object.entries(lab.provider_comparisons).map(([label,row])=><tr key={label}><th scope="row">{label}</th>
          <td>{percent(row.accuracy)}</td><td>{row.macro_f1.toFixed(3)}</td><td>{row.model_calls ?? '—'}</td></tr>)}</tbody>
      </table></div>}
      <details className="agent-capability"><summary>Per-class results and confusion matrix</summary>
        <div className="engine-table"><table><caption>Rows are actual labels. Columns are predictions.</caption>
          <thead><tr><th scope="col">Label</th>{lab.confusion.labels.map((label,index)=><th scope="col" key={label} title={label}>{index+1}</th>)}
            <th scope="col">Recall</th></tr></thead>
          <tbody>{lab.confusion.labels.map((label,row)=><tr key={label}>
            <th scope="row">{row+1}. {readable(label)}</th>{lab.confusion.counts[row].map((count,column)=>
              <td key={column} style={count>0 ? {background:'var(--surface-hover)'} : undefined}>{count}</td>)}
            <td>{percent(lab.per_class[label].recall)}</td>
          </tr>)}</tbody></table></div>
      </details>
      <details className="agent-capability"><summary>Confidence and selective error</summary>
        <div className="engine-table"><table><caption>Frozen risk and coverage</caption>
          <thead><tr><th scope="col">Threshold</th><th scope="col">Coverage</th><th scope="col">Accepted</th><th scope="col">Error among accepted</th></tr></thead>
          <tbody>{lab.calibration.risk_coverage.map((row)=><tr key={row.threshold}><th scope="row">{percent(row.threshold)}</th>
            <td><div className="coverage-meter"><meter min={0} max={1} value={row.coverage} aria-label={`Coverage at ${percent(row.threshold)}`} /> <span>{percent(row.coverage)}</span></div></td><td>{row.accepted}</td><td>{row.error===null ? 'No accepted examples' : percent(row.error)}</td></tr>)}</tbody>
        </table></div>
      </details>
      <Link className="button button-outline" to={`/workspace/artifact-studio?research=${release==='v2' ? 'part-11' : 'part-10'}`}>Open research report in Artifact Studio</Link>
    </>}
    <NeuralPolicyLab />
    <EvidenceExperimentLab />
    <AveLab />
  </section>
}
