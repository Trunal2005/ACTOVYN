import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { jsonRequest, knowledge } from '../knowledge/client'
import { agent, type Summary } from '../agent/client'
import { TeachOnce as LegacyTemplates } from './LocalTools'

type Template = {
  id:string; revision:number; name:string; description:string; workflow:string; workflow_version:number
  compatible:boolean; required:string[]; optional:string[]; tools:string[]; fresh_approval:boolean; created_at:string
}
type Replay = {id:string;revision:number;status:string;model_calls:number;updated_at:string}
export const templateHeaders = { 'X-Actovyn-Agent':'1' }

function send<T>(path:string, method:string, value?:object) {
  const options = value ? jsonRequest('POST',value) : undefined
  return knowledge<T>(path,{...options,method,headers:{...options?.headers,...templateHeaders}})
}

export function TeachOnce() {
  const [params] = useSearchParams()
  const [items,setItems] = useState<Template[]>([])
  const [history,setHistory] = useState<Template[]>([])
  const [runs,setRuns] = useState<Summary[]>([])
  const [executions,setExecutions] = useState<Replay[]>([])
  const [chosen,setChosen] = useState<Template|null>(null)
  const [name,setName] = useState('')
  const [description,setDescription] = useState('')
  const [source,setSource] = useState(params.get('run') ?? '')
  const [target,setTarget] = useState('')
  const [error,setError] = useState('')
  const [message,setMessage] = useState('')
  const [busy,setBusy] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    const report = (failure: Error) => {if(!controller.signal.aborted) setError(failure.message)}
    void knowledge<Template[]>('templates',{signal:controller.signal}).then(setItems,report)
    void agent<Summary[]>('runs',controller.signal).then((rows) => setRuns(rows.filter((row) => row.status==='completed')),report)
    return () => controller.abort()
  },[])

  const current = items.find((item) => item.id===chosen?.id)
  const historical = !!chosen && current?.revision!==chosen.revision
  const modified = name!==(chosen?.name ?? '') || description!==(chosen?.description ?? '')

  function show(item:Template|null) {
    setChosen(item); setName(item?.name ?? ''); setDescription(item?.description ?? '')
    setTarget('')
  }

  async function refresh(item:Template|null) {
    const list=await knowledge<Template[]>('templates')
    setItems(list); show(item)
    if (!item) {setHistory([]); setExecutions([]); return}
    const [versions,replays]=await Promise.all([
      knowledge<Template[]>(`templates/${item.id}/revisions`),
      knowledge<Replay[]>(`templates/${item.id}/runs`),
    ])
    setHistory(versions); setExecutions(replays)
  }

  async function perform(operation:()=>Promise<void>) {
    setBusy(true); setError(''); setMessage('')
    try {await operation()}
    catch (failure) {setError((failure as Error).message)}
    finally {setBusy(false)}
  }

  function select(item:Template|null) {
    if (modified && !window.confirm('Discard unsaved template edits?')) return
    void perform(() => refresh(item))
  }

  return <div className="module-page tool-editor">
    <header className="page-heading" data-vyn-guide="teach-once"><h1>Teach Once</h1>
      <p>Save a completed plan as a template, then bind fresh inputs when you use it again.</p></header>
    <div className="tool-editor-layout">
      <nav className="workspace-surface tool-library" aria-label="Workflow templates">
        <button type="button" className="button button-outline" disabled={busy} onClick={() => select(null)}>New workflow template</button>
        {!items.length && <p>No workflow templates yet.</p>}
        <ul>{items.map((item) => <li key={item.id}><button type="button" disabled={busy}
          aria-pressed={item.id===chosen?.id} onClick={() => select(item)}><strong>{item.name}</strong>
          <small>Revision {item.revision}</small></button></li>)}</ul>
      </nav>
      <form className="workspace-surface tool-edit-form" onSubmit={(event) => {
        event.preventDefault()
        if (busy || historical || !name.trim() || (chosen ? !modified : !source)) return
        void perform(async () => {
          const next = chosen ? await send<Template>(`templates/${chosen.id}`,'PUT',{
            name,description,expected_revision:chosen.revision,
          }) : await send<Template>('templates','POST',{name,description,source_run:source})
          await refresh(next); setMessage(`Saved template revision ${next.revision}.`)
        })
      }}>
        <div className="section-heading"><h2>{chosen ? 'Template details' : 'Create from a completed run'}</h2></div>
        {!chosen && !runs.length && <p><Link to="/workspace/action-agent">Open Action Agent</Link> to run a workflow first.</p>}
        {!chosen && <label>Completed run<select aria-label="Completed run" value={source} onChange={(event) => setSource(event.target.value)}>
          <option value="">Select a completed Action Agent run</option>
          {runs.map((item) => <option key={item.id} value={item.id}>{item.instruction} · {new Date(item.updated_at).toLocaleString()}</option>)}
        </select></label>}
        <label>Template name<input aria-label="Template name" required maxLength={100} value={name} disabled={historical || busy}
          onChange={(event) => setName(event.target.value)} /></label>
        <label>Description<textarea aria-label="Description" rows={3} maxLength={600} value={description} disabled={historical || busy}
          onChange={(event) => setDescription(event.target.value)} /></label>
        <div className="tool-edit-actions">
          <button className="button button-primary" disabled={busy || historical || !name.trim() || (chosen ? !modified : !source)}>Save workflow template</button>
          {chosen?.compatible && !modified && <Link className="button button-outline" to={`/workspace/action-agent?${new URLSearchParams({
            workflow:chosen.workflow,template:chosen.id,revision:String(chosen.revision),
          })}`}>Bind inputs and replay</Link>}
          {chosen && <button type="button" className="button button-outline" disabled={busy} onClick={() => void perform(async () => {
            await refresh(await send<Template>(`templates/${chosen.id}/duplicate?revision=${chosen.revision}`,'POST'))
            setMessage('Template duplicated.')
          })}>Duplicate revision</button>}
          {chosen && !historical && <button type="button" className="button button-outline" disabled={busy} onClick={() => {
            if (!window.confirm('Delete this template and its saved revisions?')) return
            void perform(async () => {await send(`templates/${chosen.id}?revision=${chosen.revision}`,'DELETE'); await refresh(null)})
          }}>Delete template</button>}
        </div>
        {chosen && <section aria-label="Saved workflow">
          <p><strong>{chosen.workflow}</strong> · definition version {chosen.workflow_version}</p>
          <p>{chosen.compatible ? chosen.fresh_approval ? 'Every replay requires fresh approval before writing.' : 'This workflow is read-only.' :
            'The saved workflow definition changed. Create a template from a newer run.'}</p>
          <p>Required inputs · {chosen.required.map((field) => field.replaceAll('_',' ')).join(', ')}</p>
          <details><summary>Allowed operations</summary><ul>{chosen.tools.map((tool) => <li key={tool}><code>{tool}</code></li>)}</ul></details>
          <label>Saved revision<select aria-label="Saved revision" value={chosen.revision} disabled={busy}
            onChange={(event) => {
              if (modified && !window.confirm('Discard unsaved template edits?')) return
              show(history.find((item) => item.revision===Number(event.target.value)) ?? chosen)
            }}>{history.map((item) => <option value={item.revision} key={item.revision}>Revision {item.revision} · {item.name}</option>)}</select></label>
          {historical && current && <button type="button" className="button button-outline" onClick={() => void perform(async () => {
            await refresh(await send<Template>(`templates/${chosen.id}/restore`,'POST',{
              revision:chosen.revision,expected_revision:current.revision,
            }))
          })}>Restore as new revision</button>}
          {history.length>1 && <label>Compare revision<select aria-label="Compare revision" value={target} onChange={(event) => setTarget(event.target.value)}>
            <option value="">Select a revision</option>{history.filter((item) => item.revision!==chosen.revision).map((item) =>
              <option key={item.revision} value={item.revision}>Revision {item.revision}</option>)}</select></label>}
          {history.filter((item) => item.revision===Number(target)).map((item) => <dl key={item.revision}>
            <dt>Revision {item.revision}</dt><dd>{item.name} · {item.description}</dd>
            <dt>Revision {chosen.revision}</dt><dd>{chosen.name} · {chosen.description}</dd>
          </dl>)}
          <h2>Replay history</h2>
          {executions.length ? <ul>{executions.map((run) => <li key={run.id}><Link to={`/workspace/action-agent?run=${run.id}`}>
            Revision {run.revision} · {run.status.replaceAll('_',' ')} · {run.model_calls} model calls</Link></li>)}</ul> :
            <p>No replays yet.</p>}
        </section>}
        {message && <p role="status">{message}</p>}
        {error && <p role="alert">{error}</p>}
      </form>
    </div>
    {localStorage.getItem('actovyn.templates.v1') && <details><summary>Earlier browser instruction drafts</summary><LegacyTemplates /></details>}
  </div>
}
