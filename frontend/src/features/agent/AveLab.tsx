import {useEffect,useState, type FormEvent} from 'react'
import {jsonRequest, knowledge} from '../knowledge/client'

type Result={prediction:string; scores:Record<string,number>; deterministic:string; activation:string}
type Status={parameters:number;updates:number;seconds:number;external_accuracy:number;synthetic_accuracy:number;closed_loop_correct:number;closed_loop_cases:number;external_confusion:number[][];synthetic_confusion:number[][];final_training_loss:number;final_development_loss:number;calibration:{threshold:number;coverage:number;error:number|null}[]}

export function AveLab(){
  const [question,setQuestion]=useState('What was the actual pressure?')
  const [answer,setAnswer]=useState('80 PSI')
  const [passage,setPassage]=useState('The pressure reading was 80 PSI. During rehearsal it was 60 PSI.')
  const [result,setResult]=useState<Result|null>(null)
  const [error,setError]=useState('')
  const [busy,setBusy]=useState(false)
  const [status,setStatus]=useState<Status|null>(null)
  useEffect(()=>{
    const controller=new AbortController()
    void knowledge<Status>('ave/status',{signal:controller.signal}).then(setStatus,()=>{})
    return ()=>controller.abort()
  },[])
  async function verify(event:FormEvent){
    event.preventDefault();setBusy(true);setResult(null);setError('')
    try{setResult(await knowledge<Result>('ave/verify',jsonRequest('POST',{question,answer,passage})))}
    catch(failure){setError(failure instanceof Error?failure.message:'Verifier unavailable')}
    finally{setBusy(false)}
  }
  return <details className="agent-capability engine-training-panel" data-testid="ave-lab"><summary>Part 20 AVE evidence verification</summary>
    <p>Live local research diagnostic using synthetic claims. Scores have no execution or approval authority.</p>
    {status&&<dl className="engine-training-readings">
      <div><dt>Parameters</dt><dd>{status.parameters}</dd></div><div><dt>Updates</dt><dd>{status.updates}</dd></div>
      <div><dt>External accuracy</dt><dd>{(status.external_accuracy*100).toFixed(1)}%</dd></div>
      <div><dt>ACTOVYN accuracy</dt><dd>{(status.synthetic_accuracy*100).toFixed(1)}%</dd></div>
      <div><dt>Closed-loop tasks</dt><dd>{status.closed_loop_correct}/{status.closed_loop_cases}</dd></div>
    </dl>}
    <form className="engine-experiment-form lab-composer" onSubmit={verify}>
      <label>Question<input required maxLength={500} value={question} onChange={e=>setQuestion(e.target.value)}/></label>
      <label>Proposed answer<input required maxLength={200} value={answer} onChange={e=>setAnswer(e.target.value)}/></label>
      <label>Candidate evidence<textarea required rows={4} maxLength={4000} value={passage} onChange={e=>setPassage(e.target.value)}/></label>
      <div><button className="button button-outline" disabled={busy}>{busy?'Verifying…':'Verify evidence'}</button></div>
    </form>
    {error&&<p role="alert">{error}</p>}
    {result&&<section aria-label="Live evidence prediction"><p>Model prediction · <strong>{result.prediction}</strong></p><p>Deterministic check · {result.deterministic}</p>
      <dl className="engine-training-readings">{Object.entries(result.scores).map(([label,score])=><div key={label}><dt>{label}</dt><dd>{(100*score).toFixed(1)}%</dd></div>)}</dl><p>Activation · {result.activation}</p></section>}
    {status&&<details className="agent-capability"><summary>Training and evaluation</summary>
      <p>15 inputs · 16 hidden units · 3 classes · {status.seconds.toFixed(2)} s. Final training loss {status.final_training_loss.toFixed(3)}, development loss {status.final_development_loss.toFixed(3)}.</p>
      {([['SQuAD-derived',status.external_confusion],['ACTOVYN-authored',status.synthetic_confusion]] as const).map(([name,confusion])=><div className="engine-table" key={name}><table><caption>{name} · actual rows and predicted columns</caption><thead><tr><th>Class</th>{['Contradicted','Insufficient','Supported'].map(label=><th key={label}>{label}</th>)}</tr></thead><tbody>{confusion.map((row,i)=><tr key={i}><th>{['Contradicted','Insufficient','Supported'][i]}</th>{row.map((value,j)=><td key={j}>{value}</td>)}</tr>)}</tbody></table></div>)}
      <div className="engine-table"><table><caption>Calibration risk and coverage</caption><thead><tr><th>Threshold</th><th>Coverage</th><th>Error</th></tr></thead><tbody>{status.calibration.map(row=><tr key={row.threshold}><td>{row.threshold}</td><td>{(100*row.coverage).toFixed(1)}%</td><td>{row.error===null?'No accepted cases':`${(100*row.error).toFixed(1)}%`}</td></tr>)}</tbody></table></div>
    </details>}
  </details>
}
