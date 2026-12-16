import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { jsonRequest, knowledge, type Collection, type Evidence } from '../knowledge/client'
import { publishArtifactActivity, type ArtifactPhase } from './artifactActivity'

type Cell = string | number | boolean | null
type Block = {kind:'paragraph'|'heading'|'code';text:string} |
  {kind:'bullets'|'numbered';items:string[]} | {kind:'table';headers:string[];rows:Cell[][]}
type Content = {title:string;sections:{title:string;blocks:Block[]}[]}
type Summary = {id:string;title:string;revision:number;created_at:string}
type Artifact = {id:string;revision:number;content:Content;provenance:{
  route:string;references:{evidence_id:string;name:string;version:number;excerpt:string}[];note:string|null
  research?:{version:string;dataset_sha256:string;evaluation_sha256:string}
}}
type Draft = {content:Content;evidence_ids:string[];note:string|null;generation_receipt:string|null;run_id:string|null;research_receipt?:string|null}
type Export = {id:string;revision:number;format:string;filename:string;bytes:number;sha256:string}
type Legacy = {id:string;title:string;content:string}
const starter:Content = {title:'',sections:[{title:'Overview',blocks:[{kind:'paragraph',text:'Write the opening section here.'}]}]}
const formats = [['pdf','PDF'],['docx','Word'],['pptx','PowerPoint'],['xlsx','Excel'],['md','Markdown'],['txt','Plain text']]

function post<T>(path:string,method:string,data?:object) {
  const options=data ? jsonRequest('POST',data) : undefined
  return knowledge<T>(path,{...options,method,headers:{...options?.headers,'X-Actovyn-Studio':'1'}})
}

function legacyDrafts(): Legacy[] {
  try {
    const rows=JSON.parse(localStorage.getItem('actovyn.artifacts.v1') ?? '[]')
    return Array.isArray(rows) ? rows.filter((item) =>
      typeof item?.id==='string' && typeof item.title==='string' && typeof item.content==='string') : []
  } catch {return []}
}

function Preview({content}:{content:Content}) {
  return <article className="artifact-preview" aria-label="Structured content preview">
    <h2>{content.title || 'Untitled artifact'}</h2>
    {content.sections.map((section,index) => <section key={index}><h3>{section.title}</h3>{section.blocks.map((block,i) => {
      if (block.kind==='table') return <div className="artifact-table" key={i}><table><thead><tr>
        {block.headers.map((header,j) => <th scope="col" key={j}>{header}</th>)}
      </tr></thead><tbody>{block.rows.map((row,j) => <tr key={j}>{row.map((value,k) => <td key={k}>{String(value ?? '')}</td>)}</tr>)}</tbody></table></div>
      if ('items' in block) {
        const Tag=block.kind==='numbered' ? 'ol' : 'ul'
        return <Tag key={i}>{block.items.map((item,j) => <li key={j}>{item}</li>)}</Tag>
      }
      if (block.kind==='code') return <pre key={i}>{block.text}</pre>
      return block.kind==='heading' ? <h4 key={i}>{block.text}</h4> : <p key={i}>{block.text}</p>
    })}</section>)}
  </article>
}

function BlockEditor({block,update}:{block:Block;update:(value:Block)=>void}) {
  if (block.kind==='table') return <div className="artifact-table">
    <table><thead><tr>{block.headers.map((header,index) => <th scope="col" key={index}>
      <input aria-label={`Column ${index+1} heading`} value={header} onChange={(event) => update({...block,
        headers:block.headers.map((value,i) => i===index ? event.target.value : value)})} /></th>)}</tr></thead>
    <tbody>{block.rows.map((row,index) => <tr key={index}>{row.map((value,i) => <td key={i}>
      <input aria-label={`Row ${index+1} column ${i+1}`} value={String(value ?? '')} onChange={(event) =>
        update({...block,rows:block.rows.map((items,r) => r!==index ? items : items.map((cell,c) => c===i ? event.target.value : cell))})} />
    </td>)}</tr>)}</tbody></table>
    <div className="tool-edit-actions">
      <button type="button" className="button button-outline" disabled={block.rows.length>=120}
        onClick={() => update({...block,rows:[...block.rows,block.headers.map(() => '')]})}>Add row</button>
      <button type="button" className="button button-outline" disabled={!block.rows.length}
        onClick={() => update({...block,rows:block.rows.slice(0,-1)})}>Remove last row</button>
      <button type="button" className="button button-outline" disabled={block.headers.length>=10}
        onClick={() => update({...block,headers:[...block.headers,`Column ${block.headers.length+1}`],
          rows:block.rows.map((row) => [...row,''])})}>Add column</button>
    </div>
  </div>
  if ('items' in block) return <label>List items<textarea aria-label="List items" rows={3} value={block.items.join('\n')}
    onChange={(event) => update({...block,items:event.target.value.split('\n')})} /></label>
  return <label>{block.kind==='code' ? 'Code' : block.kind==='heading' ? 'Heading' : 'Paragraph'}
    <textarea aria-label={block.kind==='paragraph' ? 'Paragraph' : block.kind} rows={4} value={block.text}
      onChange={(event) => update({...block,text:event.target.value})} /></label>
}

export function ArtifactStudio() {
  const [params] = useSearchParams()
  const [collection,setCollection] = useState(params.get('collection') ?? 'personal')
  const [collections,setCollections] = useState<Collection[]>([])
  const [items,setItems] = useState<Summary[]>([])
  const [history,setHistory] = useState<Summary[]>([])
  const [downloads,setDownloads] = useState<Export[]>([])
  const [saved,setSaved] = useState<Artifact|null>(null)
  const [content,setContent] = useState<Content>(starter)
  const [comparison,setComparison] = useState<Artifact|null>(null)
  const [refs,setRefs] = useState<string[]>([])
  const [hits,setHits] = useState<Evidence[]>([])
  const [query,setQuery] = useState('')
  const [instruction,setInstruction] = useState('')
  const [receipt,setReceipt] = useState<string|null>(null)
  const [researchReceipt,setResearchReceipt] = useState<string|null>(null)
  const [originRun,setOriginRun] = useState<string|null>(null)
  const [format,setFormat] = useState('pdf')
  const [preview,setPreview] = useState(false)
  const [pdfPage,setPdfPage] = useState(0)
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  const [message,setMessage] = useState('')
  const [legacy] = useState(legacyDrafts)
  useEffect(() => () => publishArtifactActivity(null),[])
  const current=items.find((item) => item.id===saved?.id)
  const historical=!!saved && !!current && saved.revision!==current.revision
  const baseline=saved?.content ?? starter
  const dirty=JSON.stringify(content)!==JSON.stringify(baseline) ||
    refs.join(',')!==(saved?.provenance.references.map((item) => item.evidence_id) ?? []).join(',')
  const scoped=(path='')=>`artifacts${path}?${new URLSearchParams({collection})}`

  useEffect(() => {
    const abort=new AbortController()
    void knowledge<Collection[]>('collections',{signal:abort.signal}).then(setCollections,(reason: Error) => {
      if (!abort.signal.aborted) setError(reason.message)
    })
    return () => abort.abort()
  },[])

  useEffect(() => {
    const abort=new AbortController()
    setItems([]); setSaved(null); setContent(starter); setRefs([]); setHits([]); setHistory([]); setDownloads([])
    setReceipt(null); setResearchReceipt(null); setOriginRun(null); setComparison(null)
    void knowledge<Summary[]>(`artifacts?${new URLSearchParams({collection})}`,{signal:abort.signal}).then((rows) => {
      if (!abort.signal.aborted) setItems(rows)
    },(reason: Error) => {if (!abort.signal.aborted) setError(reason.message)})
    return () => abort.abort()
  },[collection])

  async function perform(operation:()=>Promise<void>,phase?:ArtifactPhase) {
    setBusy(true); setMessage(''); setError('')
    if (phase) publishArtifactActivity(phase)
    try {await operation(); if (phase) publishArtifactActivity('completed')}
    catch(failure) {setError((failure as Error).message); if (phase) publishArtifactActivity('failed')}
    finally {setBusy(false)}
  }

  async function open(value:Artifact|null) {
    setSaved(value); setContent(value?.content ?? starter); setComparison(null); setReceipt(null); setResearchReceipt(null); setOriginRun(null)
    setPdfPage(0)
    setRefs(value?.provenance.references.map((item) => item.evidence_id) ?? [])
    if (!value) {setHistory([]); setDownloads([]); return}
    const [revisions,exports]=await Promise.all([
      knowledge<Summary[]>(scoped(`/${value.id}/revisions`)),
      knowledge<Export[]>(scoped(`/${value.id}/exports`)),
    ])
    setHistory(revisions); setDownloads(exports)
  }

  function allowDiscard() {return !dirty || window.confirm('Discard the unsaved artifact edits?')}

  async function library() {setItems(await knowledge<Summary[]>(scoped()))}

  function generate(useModel:boolean,fromRun=false) {
    if (!allowDiscard()) return
    void perform(async () => {
      const draft=await post<Draft>(scoped('/draft'),'POST',fromRun ?
        {title:'Verified agent result',agent_run:params.get('run')} :
        {title:content.title.trim() || 'Untitled artifact',instruction,evidence_ids:refs,use_model:useModel})
      await open(null)
      setContent(draft.content); setRefs(draft.evidence_ids); setReceipt(draft.generation_receipt)
      setOriginRun(draft.run_id)
      setMessage(draft.note ?? 'Draft prepared. Save it when ready.')
    },'drafting')
  }

  function researchDraft() {
    if (!allowDiscard()) return
    void perform(async () => {
      const draft=await post<Draft>(scoped('/research-draft')+(params.get('research')==='part-11' ? '&release=v2' : ''),'POST')
      await open(null)
      setContent(draft.content); setResearchReceipt(draft.research_receipt ?? null)
      setMessage(draft.note ?? 'Research draft prepared.')
    },'drafting')
  }

  function updateSection(index:number,change:(section:Content['sections'][number])=>Content['sections'][number]) {
    setContent({...content,sections:content.sections.map((section,i) => i===index ? change(section) : section)})
  }

  return <div className="module-page tool-editor artifact-studio">
    <header className="page-heading" data-vyn-guide="artifact-studio"><h1>Artifact Studio</h1>
      <p>Build a draft, review its sources, and export a saved revision.</p></header>
    <label className="artifact-collection">Artifact collection <select value={collection} disabled={busy}
      onChange={(event) => {if(allowDiscard()) setCollection(event.target.value)}}>
      {collections.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
    </select></label>
    <div className="tool-editor-layout">
      <nav className="workspace-surface tool-library" aria-label="Saved artifacts">
        <button type="button" className="button button-outline" disabled={busy} onClick={() => {
          if (allowDiscard()) void open(null)
        }}>New artifact</button>
        {!items.length && <p>No saved artifacts in this collection.</p>}
        <ul>{items.map((item) => <li key={item.id}><button type="button" disabled={busy} aria-pressed={saved?.id===item.id}
          onClick={() => {if(allowDiscard()) void perform(async () => open(await knowledge<Artifact>(scoped(`/${item.id}`))))}}>
          <strong>{item.title}</strong><small>Revision {item.revision}</small></button></li>)}</ul>
      </nav>
      <div className="workspace-surface tool-edit-form">
        <div className="section-heading"><h2>{saved ? `Revision ${saved.revision}` : 'Draft editor'}</h2></div>
        <div className="tool-edit-actions">
          <button className="button button-outline" type="button" aria-pressed={preview} onClick={() => setPreview(!preview)}>Structured preview</button>
          {params.get('run') && <button className="button button-outline" type="button" disabled={busy} onClick={() => generate(false,true)}>Prepare verified agent result</button>}
          {['part-10','part-11'].includes(params.get('research') ?? '') && <button className="button button-outline" type="button" disabled={busy} onClick={researchDraft}>Prepare {params.get('research')==='part-11' ? 'Part 11' : 'Part 10'} research report</button>}
        </div>
        {historical && <p role="status">Viewing saved revision {saved?.revision}. Restore it to make changes.</p>}
        {preview || historical ? <Preview content={content} /> : <fieldset className="artifact-editor" disabled={busy}>
          <label>Title<input aria-label="Title" value={content.title} maxLength={120}
            onChange={(event) => setContent({...content,title:event.target.value})} /></label>
          {content.sections.map((section,index) => <section className="artifact-section" key={index}>
            <label>Section title<input aria-label={`Section ${index+1} title`} value={section.title} maxLength={120}
              onChange={(event) => updateSection(index,(item) => ({...item,title:event.target.value}))} /></label>
            {section.blocks.map((block,i) => <div className="artifact-block" key={i}>
              <BlockEditor block={block} update={(next) => updateSection(index,(item) => ({...item,
                blocks:item.blocks.map((value,j) => j===i ? next : value)}))} />
              <button type="button" className="button button-outline" disabled={section.blocks.length<2}
                onClick={() => updateSection(index,(item) => ({...item,blocks:item.blocks.filter((_,j) => j!==i)}))}>Remove block</button>
            </div>)}
            <div className="tool-edit-actions">
              <label>Add content<select aria-label={`Add a block to section ${index+1}`} value="" disabled={section.blocks.length>=20}
                onChange={(event) => {
                  const kind=event.target.value
                  const block:Block=kind==='table' ? {kind,headers:['Label','Value'],rows:[['','']]} :
                    kind==='bullets' || kind==='numbered' ? {kind,items:['New item']} :
                      {kind:kind==='code' || kind==='heading' ? kind : 'paragraph',text:'New content'}
                  updateSection(index,(item) => ({...item,blocks:[...item.blocks,block]}))
                }}>
                <option value="">Choose a block…</option><option value="paragraph">Paragraph</option><option value="heading">Heading</option>
                <option value="bullets">Bullet list</option><option value="numbered">Numbered list</option><option value="code">Code</option>
                <option value="table">Table</option>
              </select></label>
              <button type="button" className="button button-outline" disabled={index===0} onClick={() => {
                const sections=content.sections.slice()
                ;[sections[index-1],sections[index]]=[sections[index],sections[index-1]]
                setContent({...content,sections})
              }}>Move section up</button>
              <button type="button" className="button button-outline" disabled={content.sections.length<2}
                onClick={() => setContent({...content,sections:content.sections.filter((_,i) => i!==index)})}>Remove section</button>
            </div>
          </section>)}
          <button type="button" className="button button-outline" disabled={content.sections.length>=20}
            onClick={() => setContent({...content,sections:[...content.sections,{title:'New section',blocks:[{kind:'paragraph',text:'New content'}]}]})}>Add section</button>
        </fieldset>}
        <button type="button" className="button button-primary" disabled={busy || historical || !dirty || !content.title.trim()} onClick={() => {
          void perform(async () => {
            const next=await post<Artifact>(scoped(saved ? `/${saved.id}` : ''),saved ? 'PUT' : 'POST',{
              content,evidence_ids:refs,expected_revision:saved?.revision ?? 0,generation_receipt:receipt,agent_run:originRun,
              research_receipt:researchReceipt,research_release:params.get('research')==='part-11' ? 'v2' : 'v1',
            })
            await library(); await open(next); setMessage(`Saved artifact revision ${next.revision}.`)
          })
        }}>Save artifact revision</button>
        {receipt && <button type="button" className="button button-outline" onClick={() => setReceipt(null)}>Clear AI draft attribution</button>}
        {error && <p role="alert">{error}</p>}
        {message && <p role="status">{message}</p>}
      </div>
      <aside className="workspace-surface tool-edit-form artifact-inspector" aria-label="Artifact sources and exports">
        <h2>Sources and exports</h2>
        {saved?.provenance.research && <details><summary>Registered experiment v{saved.provenance.research.version}</summary>
          <p className="tool-preview">Evaluation SHA-256 {saved.provenance.research.evaluation_sha256}</p>
          <p className="tool-preview">Dataset SHA-256 {saved.provenance.research.dataset_sha256}</p>
        </details>}
        <details open={!saved}><summary>Source evidence</summary>
          <label>Search passages<input aria-label="Search passages" value={query} onChange={(event) => setQuery(event.target.value)} /></label>
          <button type="button" className="button button-outline" disabled={busy || query.trim().length<2} onClick={() => void perform(async () => {
            const result=await knowledge<{evidence:Evidence[]}>('knowledge/search',jsonRequest('POST',{
              collection_id:collection,query,limit:8,strategy:'keyword',
            }))
            setHits(result.evidence)
            if (!result.evidence.length) setMessage('No passages matched.')
          })}>Find passages</button>
          {hits.map((item) => <div className="artifact-citation" key={item.evidence_id}>
            <label><input type="checkbox" checked={refs.includes(item.evidence_id)} disabled={historical || busy || refs.length>=12 && !refs.includes(item.evidence_id)}
              onChange={(event) => {setReceipt(null); setOriginRun(null); setRefs(event.target.checked ? [...refs,item.evidence_id] : refs.filter((id) => id!==item.evidence_id))}} />
            {item.display_name}</label><p>{item.excerpt.slice(0,250)}</p>
          </div>)}
          {saved?.provenance.references.map((item) => <details key={item.evidence_id}><summary>{item.name} · source version {item.version}</summary>
            <p>{item.excerpt}</p>
          </details>)}
          <p>{refs.length} selected passages</p>
          <label>Outline instructions<textarea aria-label="Outline instructions" maxLength={800} rows={3}
            value={instruction} onChange={(event) => setInstruction(event.target.value)} /></label>
          <div className="tool-edit-actions">
            <button type="button" className="button button-outline" disabled={busy || !refs.length} onClick={() => generate(false)}>Assemble source draft</button>
            <button type="button" className="button button-outline" disabled={busy || !instruction.trim()} onClick={() => generate(true)}>Suggest outline with local AI</button>
          </div>
        </details>
        <label>Export format<select aria-label="Export format" value={format} onChange={(event) => setFormat(event.target.value)}>
          {formats.map(([value,label]) => <option value={value} key={value}>{label} (.{value})</option>)}</select></label>
        <button type="button" className="button button-outline" disabled={busy || !saved || dirty} onClick={() => {
          if (!saved) return
          void perform(async () => {
            const file=await post<Export>(scoped(`/${saved.id}/exports`),'POST',{revision:saved.revision,format})
            setDownloads([file,...downloads.filter((item) => item.id!==file.id)])
            setMessage('Export verified and ready to download.')
          },'exporting')
        }}>Export saved revision</button>
        {!saved ? <p>Save the first revision to enable downloads.</p> : dirty && <p>Save current edits before exporting.</p>}
        {saved && downloads.filter((file) => file.revision===saved.revision).map((file) => <div key={file.id}>
          <a className="button button-outline" href={`/api/v1/${scoped(`/${saved.id}/exports/${file.id}`)}`}
            title={`SHA-256 ${file.sha256}`}>Download {file.filename}</a>
          {file.format==='pdf' && <details onToggle={(event) => setPdfPage(event.currentTarget.open ? 1 : 0)}>
            <summary>Rendered PDF preview</summary>
            <label>PDF page<input aria-label="PDF page" type="number" min={1} max={200} value={pdfPage || 1}
              onChange={(event) => setPdfPage(Math.max(1,Math.min(200,Number(event.target.value)||1)))} /></label>
            {pdfPage>0 && <img alt={`Rendered PDF page ${pdfPage}`}
              src={`/api/v1/${scoped(`/${saved.id}/exports/${file.id}/preview`)}&page=${pdfPage}`} />}
          </details>}
        </div>)}
        {saved && <details><summary>Revision history</summary>
          {history.map((item) => <div className="tool-edit-actions" key={item.revision}>
            <button type="button" className="button button-outline" disabled={busy} onClick={() => {
              if (allowDiscard()) void perform(async () => open(await knowledge<Artifact>(scoped(`/${saved.id}/revisions/${item.revision}`))))
            }}>Open revision {item.revision}</button>
            {item.revision!==saved.revision && <button type="button" className="button button-outline" disabled={busy}
              onClick={() => void perform(async () => setComparison(await knowledge<Artifact>(scoped(`/${saved.id}/revisions/${item.revision}`))))}>
              Compare {item.revision}</button>}
          </div>)}
          {historical && current && <button type="button" className="button button-outline" disabled={busy} onClick={() => void perform(async () => {
            const next=await post<Artifact>(scoped(`/${saved.id}/restore`),'POST',{revision:saved.revision,expected_revision:current.revision})
            await library(); await open(next); setMessage(`Restored as revision ${next.revision}.`)
          })}>Restore as new revision</button>}
        </details>}
        {current && saved && !historical && <button type="button" className="button button-outline" disabled={busy} onClick={() => {
          if (!window.confirm('Delete this artifact, its revisions, and saved exports?')) return
          void perform(async () => {await post(`${scoped(`/${saved.id}`)}&revision=${current.revision}`,'DELETE'); await library(); await open(null)})
        }}>Delete artifact</button>}
      </aside>
    </div>
    {comparison && <section className="workspace-surface tool-edit-form" aria-label="Revision comparison">
      <h2>Revision {comparison.revision} compared with open revision {saved?.revision}</h2>
      <div className="tool-editor-layout"><Preview content={comparison.content}/><Preview content={content}/></div>
    </section>}
    {!!legacy.length && <details className="workspace-surface tool-edit-form"><summary>Import earlier browser drafts</summary>
      <p>Copy a browser draft into the chosen collection. Its original draft stays in the browser.</p>
      {legacy.map((item) => <button className="button button-outline" key={item.id} disabled={busy} onClick={() => {
        if (!allowDiscard()) return
        void perform(async () => {
          const next=await post<Artifact>(scoped(),'POST',{legacy_id:item.id,content:{
            title:item.title,sections:[{title:'Browser draft',blocks:[{kind:'paragraph',text:item.content}]}],
          }})
          await library(); await open(next); setMessage('Browser draft is available in this collection.')
        })
      }}>Import {item.title}</button>)}
    </details>}
  </div>
}
