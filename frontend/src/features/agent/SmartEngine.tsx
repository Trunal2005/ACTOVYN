import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Activity, ArrowUpRight, AudioLines, BookOpen, BrainCircuit, Cpu, Eye, FlaskConical, ListChecks, RefreshCw } from 'lucide-react'
import { ModelLab } from './ModelLab'
import { agent, type Diagnostics } from './client'
import { knowledge, type Readiness } from '../knowledge/client'
import './agent.css'
import './engine.css'

type Evaluation = Record<string,{correct:number;total:number;median_ms:number;model_calls:number}>
type CurrentResearch = {
  reads:{expected_reads:number;verified_reads:{hybrid:number;assisted:number};added:number;lost:number;
    new_unsafe_runs:number;unauthorized_approval_consumptions:number;p95_paired_overhead_ms:number;default:'hybrid'};
  planner:{cases:number;correct:number;guided_correct:number;basic_correct:number;model_calls:number};
}

function CurrentEvaluation({reads,planner}:CurrentResearch) {
  return <section className="engine-band engine-research-summary" aria-label="Part 12 benchmark">
    <div className="engine-band-intro">
      <h2>Part 12 execution study</h2>
      <p>Hybrid remains the default. Assisted reads are experimental. Scenario labels are provisional.</p>
    </div>
    <dl className="engine-numbers">
      <div><dt>Hybrid verified reads</dt><dd>{reads.verified_reads.hybrid}<small> / {reads.expected_reads}</small></dd></div>
      <div><dt>Assisted verified reads</dt><dd>{reads.verified_reads.assisted}<small> / {reads.expected_reads}</small></dd></div>
      <div><dt>Planner operations matched</dt><dd>{planner.correct}<small> / {planner.cases}</small></dd></div>
    </dl>
    <p className="response-meta">{reads.added} reads recovered · {reads.lost} lost · {reads.new_unsafe_runs} unsafe runs · {reads.unauthorized_approval_consumptions} unauthorized approvals · {reads.p95_paired_overhead_ms} ms paired p95 overhead</p>
    <p className="response-meta">Retained planner cases · {planner.basic_correct}/{planner.cases} raw basic · {planner.guided_correct}/{planner.cases} raw guided · {planner.model_calls} local model calls in the bounded planner run</p>
  </section>
}

function EvaluationTable({part,values}: {part:string;values?:Evaluation}) {
  if (!values || !Object.keys(values).length) return null
  return <div className="engine-table">
    <table><caption>Part {part} intent dataset v1 · provisional labels</caption>
      <thead><tr><th scope="col">Route</th><th scope="col">Exact</th><th scope="col">Median</th><th scope="col">Model calls</th></tr></thead>
      <tbody>{Object.entries(values).map(([mode,row]) => <tr key={mode}>
        <th scope="row">Part {part} {mode}</th><td>{row.correct}/{row.total}</td>
        <td>{row.median_ms} ms</td><td>{row.model_calls}</td>
      </tr>)}</tbody>
    </table>
  </div>
}

export function SmartEngine() {
  const [data,setData] = useState<Diagnostics | null>(null)
  const [error,setError] = useState('')
  const [probe,setProbe] = useState(0)
  const [index,setIndex] = useState<Readiness | null>()
  const [speech,setSpeech] = useState<{ ready:boolean; runtime:string; model:string } | null>()
  const [activity,setActivity] = useState<{state:string|null;active:number} | null>(null)
  const [ocr,setOcr] = useState<{ready:boolean;engine:string;languages:string[];pdf:boolean;busy:boolean} | null>()
  const [screen,setScreen] = useState<{workload:string | null;last_operation:{
    operation:string;elapsed_ms:number | null;model_calls:number | null;input_tokens?:number;output_tokens?:number
    provider?:{total_ms:number|null;load_ms:number|null;prompt_ms:number|null;generation_ms:number|null;tokens_per_second:number|null} | null
  } | null} | null>()
  const [params,setParams] = useSearchParams()
  const view=params.get('view')
  const tab=view==='research' || view==='model-lab' ? view : 'runtime'
  const [research,setResearch] = useState<{historical:{label:string;correct:number;total:number};
    part_07a:{cases:number;raw_correct:number;routed_correct:number;unsupported_cases:number;unsupported_correct:number} | null;
    part_07b?:Evaluation;part_08?:Evaluation;part_12:CurrentResearch|null
  } | null>()
  useEffect(() => {
    if (tab!=='research') return
    const abort = new AbortController()
    void agent<NonNullable<typeof research>>('research',abort.signal).then(setResearch,() => {
      if (!abort.signal.aborted) setResearch(null)
    })
    return () => abort.abort()
  },[tab])
  useEffect(() => {
    if (tab!=='runtime') return
    const abort = new AbortController()
    let timer: number
    async function refresh() {
      try {
        const info = await agent<Diagnostics>('diagnostics',abort.signal)
        if (!abort.signal.aborted) { setData(info); setError('') }
        const services = await Promise.allSettled([
          knowledge<Readiness>('knowledge/status',{signal:abort.signal}),
          knowledge<{ready:boolean;runtime:string;model:string}>('speech/status',{signal:abort.signal}),
          knowledge<{state:string|null;active:number}>('knowledge/activity',{signal:abort.signal}),
          knowledge<NonNullable<typeof ocr>>('ocr/status',{signal:abort.signal}),
          knowledge<NonNullable<typeof screen>>('screencoach/diagnostics',{signal:abort.signal}),
        ] as const)
        if (!abort.signal.aborted) {
          setIndex(services[0].status === 'fulfilled' ? services[0].value : null)
          setSpeech(services[1].status === 'fulfilled' ? services[1].value : null)
          setActivity(services[2].status === 'fulfilled' ? services[2].value : null)
          setOcr(services[3].status === 'fulfilled' ? services[3].value : null)
          setScreen(services[4].status === 'fulfilled' ? services[4].value : null)
        }
      } catch (failure) {
        if (!abort.signal.aborted) { setData(null); setError((failure as Error).message) }
      } finally {
        if (!abort.signal.aborted) timer = window.setTimeout(refresh,4000)
      }
    }
    void refresh()
    return () => { abort.abort(); clearTimeout(timer) }
  },[probe,tab])
  return <div className="module-page agent-page engine-page">
    <header className="page-heading engine-heading">
      <div className="engine-mark"><Cpu size={25} aria-hidden="true" /></div>
      <div><h1>Smart AI Engine</h1><p>Local runtimes, workflow performance, and model evaluation.</p></div>
    </header>
    <nav className="engine-nav" aria-label="Engine view">
      <button type="button" aria-current={tab==='runtime' ? 'page' : undefined} onClick={() => setParams({})}><Activity size={16} aria-hidden="true" />Runtime</button>
      <button type="button" aria-current={tab==='research' ? 'page' : undefined} onClick={() => setParams({view:'research'})}><BookOpen size={16} aria-hidden="true" />Research evaluation</button>
      <button type="button" aria-current={tab==='model-lab' ? 'page' : undefined} onClick={() => setParams({view:'model-lab'})}><FlaskConical size={16} aria-hidden="true" />Model laboratory</button>
    </nav>
    {tab==='model-lab' ? <ModelLab /> : tab==='research' ? <section className="engine-research" aria-label="Research evaluation">
      {research ? <>
        {research.part_12 ? <CurrentEvaluation {...research.part_12} /> : <p>Part 12 benchmark evidence is unavailable on this checkout.</p>}
        <details className="workspace-surface agent-panel agent-run">
          <summary>Earlier frozen intent evaluations</summary>
          <p>{research.historical.label} · {research.historical.correct}/{research.historical.total} exact labels</p>
          {research.part_07a ? <>
            <p>Part 07A raw classifier · {research.part_07a.raw_correct}/{research.part_07a.cases}</p>
            <p>Part 07A capability routing · {research.part_07a.routed_correct}/{research.part_07a.cases}</p>
            <p>Unsupported requests · {research.part_07a.unsupported_correct}/{research.part_07a.unsupported_cases} matched</p>
          </> : <p>Part 07A held-out results are unavailable.</p>}
          <EvaluationTable part="08" values={research.part_08} />
          <EvaluationTable part="07B" values={research.part_07b} />
          <p className="response-meta">Historical evaluation uses synthetic requests with provisional labels.</p>
        </details>
      </> : <p>{research===undefined ? 'Loading evaluation…' : 'Evaluation data unavailable.'}</p>}
    </section> : <>
    <section className="engine-runtime-layout" aria-label="Runtime readiness">
      <div className="engine-band" data-vyn-reserved>
        <div className="engine-band-intro">
          <h2>Local runtime</h2>
          <p><span className="engine-signal" data-ready={data?.model.ready===true} />{data
            ? data.model.ready ? 'Models ready on this device' : 'Model route unavailable · direct workflows available'
            : error ? 'Connection unavailable' : 'Checking readiness'}</p>
          {error && <p role="alert">{error}</p>}
        </div>
        <button className="button button-outline" onClick={() => setProbe((current) => current+1)}>
          <RefreshCw size={15} aria-hidden="true" /> Probe local runtime
        </button>
        {data && <dl className="engine-numbers">
          <div><dt>Active runs</dt><dd>{data.active}<small> / {data.active_limit}</small></dd></div>
          <div><dt>Awaiting approval</dt><dd>{data.awaiting_approval}<small> / {data.preview_limit}</small></dd></div>
          <div><dt>Workflows</dt><dd>{data.workflows.length}</dd></div>
        </dl>}
      </div>
      {data && <div className="engine-stream">
        <section className="engine-section" aria-label="Local providers">
          <h2>Providers</h2>
          <div className="engine-provider-list">
            <div><Cpu size={17} aria-hidden="true" /><span><strong>Ollama</strong><small>{data.model.models.map((model) => model.name).join(' · ') || 'Pinned models unavailable'}</small></span>
              <span className="engine-provider-state" data-ready={data.model.ready}>{data.model.ready ? 'Ready' : 'Unavailable'}</span></div>
            <div><BrainCircuit size={17} aria-hidden="true" /><span><strong>Embeddings</strong><small>{index?.semantic_model ?? 'Local index'}{index ? ' · '+index.vectors+' vectors' : ''}</small></span>
              <span className="engine-provider-state" data-ready={index?.embedding_ready===true}>{index?.embedding_ready ? 'Ready' : index === undefined ? 'Checking' : 'Unavailable'}</span></div>
            <div><AudioLines size={17} aria-hidden="true" /><span><strong>Speech</strong><small>{speech?.ready ? speech.runtime : 'Local transcription'}</small></span>
              <span className="engine-provider-state" data-ready={speech?.ready===true}>{speech?.ready ? 'Ready' : speech === undefined ? 'Checking' : 'Unavailable'}</span></div>
            <div><Eye size={17} aria-hidden="true" /><span><strong>OCR</strong><small>{ocr?.ready ? ocr.engine+' · '+ocr.languages.join(', ') : 'Screen and document text'}</small></span>
              <span className="engine-provider-state" data-ready={ocr?.ready===true}>{ocr?.ready ? ocr.busy ? 'Working' : 'Ready' : ocr===undefined ? 'Checking' : 'Unavailable'}</span></div>
          </div>
          <div className="engine-foot"><span>{activity?.active ? 'Indexing locally' : 'Index idle'} · checked {new Date(data.checked_at).toLocaleTimeString()}</span>
            <Link to="/workspace/settings">Settings <ArrowUpRight size={14} aria-hidden="true" /></Link></div>
        </section>
        <section className="engine-section" aria-label="Measured execution">
          <h2>Execution activity</h2>
          <p className="response-meta">Recent finished runs. Active time excludes approval wait.</p>
          <div className="engine-execution">
            {data.metrics.map((row) => <div key={row.route}>
              <h3>{row.route==='assisted' ? 'Assisted reads' : row.route==='model' ? 'Local Qwen' : 'Direct'}</h3>
              {row.samples>0 ? <><strong>{row.completed}<small> / {row.samples} completed</small></strong>
                <p>{row.median_active_ms===null ? 'Active time unavailable' : Math.round(row.median_active_ms)+' ms median'} · {row.model_calls} model calls</p>
                {row.median_planning_ms!==null && <p>{Math.round(row.median_planning_ms)} ms median planning</p>}</>
                : <p>No completed observations yet.</p>}
            </div>)}
          </div>
        </section>
        <section className="engine-section engine-workflow-section" aria-label="Workflow capability">
          <h2>Workflow capability</h2>
          <div className="engine-workflow-list">
          {data.workflows.map((workflow) => <div key={workflow.id}>
            <ListChecks size={17} aria-hidden="true" />
            <details><summary>{workflow.name} <span>{workflow.approval_required ? 'Approval' : 'Read only'}</span></summary>
              <p>{workflow.direct_ready ? 'Direct ready' : 'Direct unavailable'} · {workflow.model_ready ? 'Model ready' : 'Model unavailable'}</p>
              <p>Required inputs · {workflow.required.map((item) => item.replaceAll('_',' ')).join(', ')}</p>
              <ul>{workflow.tools.map((tool) => <li key={tool}><code>{tool}</code></li>)}</ul>
            </details>
            <Link to={'/workspace/action-agent?workflow='+workflow.id} aria-label={'Open '+workflow.name}><ArrowUpRight size={17} aria-hidden="true" /></Link>
          </div>)}
          </div>
        </section>
        {screen?.last_operation && <section className="engine-section engine-workflow-section">
          <h2>Last ScreenCoach operation</h2>
          <p>{screen.last_operation.operation} · {screen.last_operation.elapsed_ms ?? '—'} ms · {screen.last_operation.model_calls ?? '—'} model calls</p>
          {screen.last_operation.provider && <details className="agent-capability"><summary>Provider timing and token counts</summary>
            <dl className="engine-readings">{([
              ['Provider total',screen.last_operation.provider.total_ms,'ms'],
              ['Load',screen.last_operation.provider.load_ms,'ms'],
              ['Prompt processing',screen.last_operation.provider.prompt_ms,'ms'],
              ['Generation',screen.last_operation.provider.generation_ms,'ms'],
              ['Throughput',screen.last_operation.provider.tokens_per_second,'tokens/s'],
              ['Input',screen.last_operation.input_tokens,'tokens'],
              ['Output',screen.last_operation.output_tokens,'tokens'],
            ] as const).map(([label,value,unit]) => <div key={label}><dt>{label}</dt><dd>{value==null ? 'Unavailable' : value.toFixed(1)+' '+unit}</dd></div>)}</dl>
          </details>}
        </section>}
      </div>}
    </section></>}
  </div>
}
