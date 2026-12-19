import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { Activity, ArrowUp, ArrowUpRight, ChevronDown, ChevronRight, Command, Cpu, FileText, GitBranch, House, Layers3, Menu, Mic, Monitor, Moon, PanelLeft, PanelLeftClose, RotateCw, Search, Settings2, ShieldCheck, X, Zap } from 'lucide-react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { Brand } from '../../components/Brand'
import AnimatedContent from '../../components/react-bits/AnimatedContent'
import { modelLabel, useLocal } from '../../services/local'
import { useCommands, type Mode } from '../../services/commands'
import { usePreferences } from '../mascot/preferences'
import { qualities, type Quality } from '../mascot/three/Stage'
import { CommandResult } from './CommandResult'
import { agent, statusLabel as runLabel, type Summary } from '../agent/client'
import { modules } from './modules'
import { WorkspaceSearch } from './WorkspaceSearch'
import './workspace.css'

const base = '/workspace'
const ScreenCoach = lazy(() => import('../screen/ScreenCoach'))
const ActionAgent = lazy(() => import('../agent/ActionAgent').then(({ActionAgent}) => ({default:ActionAgent})))
const SmartEngine = lazy(() => import('../agent/SmartEngine').then(({SmartEngine}) => ({default:SmartEngine})))
const Knowledge = lazy(() => import('../knowledge/Knowledge').then(({Knowledge}) => ({default:Knowledge})))
const Repositories = lazy(() => import('../knowledge/Repositories').then(({Repositories}) => ({default:Repositories})))
const MeetingFlow = lazy(() => import('../knowledge/MeetingFlow').then(({MeetingFlow}) => ({default:MeetingFlow})))
const TeachOnce = lazy(() => import('./TeachOnce').then(({TeachOnce}) => ({default:TeachOnce})))
const ArtifactStudio = lazy(() => import('./ArtifactStudio').then(({ArtifactStudio}) => ({default:ArtifactStudio})))

const sections = [
  { name: 'Workspace', ids: ['action-agent', 'teach-once'] },
  { name: 'Intelligence', ids: ['meeting-flow', 'github', 'architecture', 'screen-coach'] },
  { name: 'Resources', ids: ['documents', 'memory', 'artifact-studio'] },
  { name: 'System', ids: ['smart-engine'] },
]

function statusLabel(status: 'loading' | 'connected' | 'disconnected') {
  return { loading: 'Checking backend', disconnected: 'Backend disconnected', connected: 'Backend connected' }[status]
}

function LocalStatus({ id = 'system' }: { id?: string }) {
  const { connection, model, system, retry } = useLocal()
  const { inventory, selected } = useCommands()
  return <section className="inspector-section" data-vyn-guide={id} data-vyn-reserved aria-labelledby={`${id}-title`}>
    <div className="section-heading">
      <Cpu size={16} /><h2 id={`${id}-title`}>Local system</h2>
      <button onClick={retry} className="icon-button quiet" aria-label="Retry local connection" disabled={connection.status === 'loading'}><RotateCw size={15} /></button>
    </div>
    <dl className="system-readout" aria-live="polite">
      <div><dt>Backend</dt><dd className={`status ${connection.status}`}><i />{statusLabel(connection.status)}</dd></div>
      <div><dt>Local AI</dt><dd>{selected ? `${selected} · ready locally` : inventory?.reachable ? 'No eligible model installed' : modelLabel(model)}</dd></div>
      {system && <div><dt>Machine</dt><dd>{system.os} · {system.logical_cores ?? 'Unknown'} threads{system.memory_gib ? ` · ${system.memory_gib} GiB RAM` : ''}</dd></div>}
    </dl>
  </section>
}

function Settings() {
  const prefs = usePreferences()
  const { inventory, selected, refresh, clear, busy, benchmarks } = useCommands()
  const reports = benchmarks.filter((report) => report.model === selected)
  return <div className="settings-content">
    <header className="page-heading"><h1>Settings</h1><p>Manage your local workspace and how VYN moves.</p></header>
    <section className="workspace-surface settings-panel" data-vyn-guide="settings" data-vyn-reserved aria-labelledby="appearance-title">
      <div className="section-heading"><Settings2 size={16} /><h2 id="appearance-title">VYN and motion</h2></div>
      <label className="setting"><span><strong>Enable VYN</strong><small>Show the companion and local product guide.</small></span><input type="checkbox" checked={prefs.mascot} onChange={(event) => prefs.set({ mascot: event.target.checked })} /></label>
      <label className="setting"><span><strong>Autonomous exploration</strong><small>Allow occasional short trips when safe space is available.</small></span><input type="checkbox" checked={prefs.autonomy} onChange={(event) => prefs.set({ autonomy: event.target.checked })} /></label>
      <label className="setting"><span><strong>Enable motion</strong><small>Allow decorative gestures and animated movement.</small></span><input type="checkbox" checked={prefs.motion} onChange={(event) => prefs.set({ motion: event.target.checked })} /></label>
      <label className="setting"><span><strong>Reduce motion</strong><small>Use static guidance. System reduced-motion preferences also apply.</small></span><input type="checkbox" checked={prefs.reduceMotion} onChange={(event) => prefs.set({ reduceMotion: event.target.checked })} /></label>
      <label className="setting"><span><strong>Drag character</strong><small>Move VYN directly or drop it on a guide target.</small></span><input type="checkbox" checked={prefs.dragEnabled} onChange={(event) => prefs.set({ dragEnabled: event.target.checked })} /></label>
      <label className="setting"><span><strong>Throw character</strong><small>Allow a short bounded toss after a fast release.</small></span><input type="checkbox" disabled={!prefs.dragEnabled} checked={prefs.throwEnabled} onChange={(event) => prefs.set({ throwEnabled: event.target.checked })} /></label>
      <label className="setting"><span><strong>Rendering quality</strong><small>Choose Static to use the supplied illustration.</small></span><select value={prefs.quality} onChange={(event) => prefs.set({ quality: event.target.value as Quality })}>{qualities.map((name) => <option key={name} value={name}>{name}</option>)}</select></label>
      <label className="setting"><span><strong>Resource-saving mode</strong><small>Lower the frame rate and keep VYN near its dock.</small></span><input type="checkbox" checked={prefs.lowResource} onChange={(event) => prefs.set({ lowResource: event.target.checked })} /></label>
      <div className="settings-actions">
        <button className="button button-outline" onClick={prefs.restoreDock} disabled={!prefs.mascot}><RotateCw size={15} /> Restore VYN to dock</button>
        <button className="button button-outline" onClick={prefs.sleepNow} disabled={!prefs.mascot}><Moon size={15} /> Let VYN sleep</button>
      </div>
    </section>
    <section className="workspace-surface settings-panel" data-vyn-reserved>
      <div className="section-heading"><Cpu size={16} /><h2>Local inference</h2></div>
      <label className="setting"><span><strong>Local model</strong><small>{selected ? 'Ready on the private Ollama process.' : 'No eligible model is ready on the private Ollama process.'}</small></span>
        <select aria-label="Local model" value={selected} disabled={!inventory?.ready || busy} onChange={(event) => prefs.set({ model: event.target.value })}>
          {!inventory?.ready && <option value="">Unavailable</option>}
          {inventory?.models.map(({ name, quantization }) => <option key={name} value={name}>{name} · {quantization}</option>)}
        </select></label>
      {selected && <p className="response-meta">{inventory?.context_tokens} context tokens · {inventory?.output_tokens} output limit · one run at a time</p>}
      {selected && (reports.length ? <ul className="benchmark-list">{reports.map((report) =>
        <li key={report.condition}>{report.condition === 'baseline' ? 'Renderer-free benchmark' : 'Balanced VYN benchmark'} · {report.passed}/{report.cases} rubric checks
          {report.median_seconds != null && ` · ${report.median_seconds} s median`}</li>)}</ul> :
        <p className="response-meta">No benchmark results for this model on this device.</p>)}
      <div className="settings-actions">
        <button className="button button-outline" onClick={refresh}>Refresh model status</button>
        <button className="button button-outline" disabled={busy} onClick={clear}>Clear saved response</button>
      </div>
    </section>
    <LocalStatus id="settings-system" />
    <section className="inspector-section"><div className="section-heading"><ShieldCheck size={16} /><h2>Zero-cost policy</h2></div>
      <p>ACTOVYN runs on localhost. This workspace requires no subscription or paid inference.</p>
      <p>Run <code>CHECK_ACTOVYN.cmd</code> to verify installed models, speech, OCR and demonstration media.</p>
    </section>
  </div>
}

const draftKey = 'actovyn.command-draft.v1'
type Draft = { text: string; context: string }

function loadDraft(): Draft {
  try {
    const saved = JSON.parse(localStorage.getItem(draftKey) ?? 'null')
    return {
      text: typeof saved?.text === 'string' ? saved.text : '',
      context: ['personal', ...modules.map(({ id }) => id)].includes(saved?.context) ? saved.context : 'personal',
    }
  } catch {
    return { text: '', context: 'personal' }
  }
}

const gettingStartedKey = 'actovyn.getting-started.dismissed'

function GettingStarted() {
  const [dismissed, setDismissed] = useState(() => {
    try { return localStorage.getItem(gettingStartedKey) === 'true' }
    catch { return false }
  })
  if (dismissed) return null

  return <section className="workspace-surface getting-started" aria-labelledby="getting-started-title" data-vyn-reserved>
    <header className="section-heading"><h2 id="getting-started-title">Get started</h2>
      <button className="icon-button quiet" aria-label="Dismiss getting started" onClick={() => {
        setDismissed(true)
        try { localStorage.setItem(gettingStartedKey, 'true') } catch { /* Dismiss for this visit. */ }
      }}><X size={16} aria-hidden="true" /></button>
    </header>
    <div className="getting-started-links">
      <Link to={base+'/documents'}>Upload a document</Link>
      <Link to={base+'/meeting-flow'}>Process a meeting</Link>
      <Link to={base+'/github'}>Import a repository</Link>
      <Link to={base+'/action-agent'}>Plan a local action</Link>
      <Link to="/demo">Watch the walkthrough</Link>
      <Link to={base+'/settings'}>Check local AI readiness</Link>
    </div>
  </section>
}

function Overview() {
  const navigate = useNavigate()
  const { reduced } = usePreferences()
  const { selected, busy, canCancel, submit, countWords, cancel, run } = useCommands()
  const { connection } = useLocal()
  const [mode, setMode] = useState<Mode | 'count' | 'agent'>('text')
  const [contextView, setContextView] = useState<'general'|'knowledge'|'repository'|'meeting'>('general')
  const [draft, setDraft] = useState(loadDraft)
  const [saved, setSaved] = useState(() => Boolean(draft.text))
  useEffect(() => {
    try {
      localStorage.setItem(draftKey, JSON.stringify(draft))
      setSaved(Boolean(draft.text))
    } catch {
      setSaved(false)
    }
  }, [draft])

  return <AnimatedContent reduced={reduced}>
    <div className="work-layout">
      <div className="work-primary">
        <header className="page-heading workspace-welcome">
          <h1>Workspace overview</h1>
          <p>Ask VYN a question or start a task with the sources you choose.</p>
        </header>
        <div className="workspace-context" aria-label="Choose a question source">
          {([{ value:'general', label:'General', Icon:Command },{ value:'knowledge', label:'Documents & memory', Icon:FileText },
             { value:'repository', label:'Repository', Icon:GitBranch },{ value:'meeting', label:'Meeting', Icon:Mic }] as const).map(({value,label,Icon}) =>
            <button key={value} type="button" aria-pressed={contextView===value} onClick={() => setContextView(value)}><Icon size={16} aria-hidden />{label}</button>)}
        </div>
        {contextView!=='general' ? <Suspense fallback={<p role="status">Loading context…</p>}>
          {contextView==='meeting' ? <MeetingFlow embedded /> : contextView==='repository' ? <Repositories embedded /> : <Knowledge view="workspace" />}
        </Suspense> : <>
        <form className="workspace-surface composer" data-vyn-guide="command" data-vyn-reserved aria-labelledby="composer-title"
          onSubmit={(event) => {
            event.preventDefault()
            if (mode === 'agent') navigate(`${base}/action-agent`, { state: { instruction: draft.text } })
            else void (mode === 'count' ? countWords(draft.text) : submit(draft.text, mode, draft.context))
          }}>
          <div className="section-heading"><h2 id="composer-title"><label htmlFor="command">What would you like to accomplish?</label></h2></div>
          <textarea id="command" placeholder="Describe a task, question, or workflow…" value={draft.text}
            maxLength={3200} aria-describedby="command-readiness" onChange={(event) => setDraft({ ...draft, text: event.target.value })} />
          <div className="composer-bar">
            <div className="composer-options">
            <label className="context-select"><Command size={14} />
              <select aria-label="Execution mode" value={mode} onChange={(event) => setMode(event.target.value as Mode | 'count' | 'agent')}>
                <option value="text">Local conversation</option>
                <option value="extract">Extract action items</option>
                <option value="tool">AI tool selection</option>
                <option value="count">Word count</option>
                <option value="agent">Action Agent · select context</option>
              </select><ChevronDown size={13} aria-hidden="true" />
            </label>
            <label className="context-select"><Layers3 size={15} /><span>Topic</span>
              <select aria-label="Draft context" title="Topic label only. Choose Documents & memory to select evidence." value={draft.context} onChange={(event) => setDraft({ ...draft, context: event.target.value })}>
                <option value="personal">Personal</option>
                {modules.map(({ id, name }) => <option key={id} value={id}>{name}</option>)}
              </select>
              <ChevronDown size={13} aria-hidden="true" />
            </label>
            </div>
            {busy ? <button type="button" className="button button-outline run-button" disabled={!canCancel} onClick={() => void cancel()}>Cancel run</button> :
              <button type="submit" className="button button-primary run-button" disabled={!(mode === 'count' || mode === 'agent' ? connection.status === 'connected' : selected) || !draft.text.trim()}
                aria-describedby="command-readiness">{mode === 'agent' ? 'Continue to Action Agent' : 'Run command'} <ArrowUp size={15} /></button>}
          </div>
        </form>
        <div className="composer-meta"><span id="command-readiness"><i /> {mode === 'agent' ? 'Choose scoped records and review the plan. Local changes require explicit approval.' : mode === 'count' ? 'Word count · results appear below' : selected ? `Local model · ${selected}` : 'Local model unavailable'}</span><span aria-live="polite">{saved ? 'Draft saved on this device' : 'Drafts stay on this device'}</span></div>
        <CommandResult />
        </>}

        <GettingStarted />
        <section className="workspace-start" aria-labelledby="quick-work-title">
          <h2 id="quick-work-title">Start with a task</h2>
          <div>
            <Link to="/workspace/screen-coach"><Monitor size={17} /> Explain something on my screen <ChevronRight size={15} /></Link>
            <button type="button" onClick={() => { setContextView('knowledge'); document.getElementById('workspace-main')?.focus() }}>
              <FileText size={17} /> Ask about a document <ChevronRight size={15} /></button>
            <Link to="/workspace/action-agent" state={{instruction:'Draft a local issue for the selected meeting task.'}}>
              <Zap size={17} /> Prepare a local issue draft <ChevronRight size={15} /></Link>
          </div>
        </section>
        <section className="workspace-modules" id="workspace-modules" aria-labelledby="module-list-title">
          <div className="section-heading" data-vyn-guide="modules"><h2 id="module-list-title">Explore tools</h2></div>
          <div className="tool-groups">
            {sections.map(({ name, ids }) => <div className="tool-group" key={name}>
              <h3>{name}</h3>
              {ids.map((id) => {
                const module = modules.find((entry) => entry.id === id)!
                return <Link key={id} to={`${base}/${id}`} className="tool-row" data-vyn-guide={id}>
                  <module.icon size={17} /><span>{module.name}</span><ChevronRight size={15} />
                </Link>
              })}
            </div>)}
          </div>
        </section>
      </div>
      <aside className="work-inspector" aria-label="Workspace inspector">
        <LocalStatus />
        <section className="inspector-section" data-vyn-reserved>
          <div className="section-heading"><Activity size={16} /><h2>Activity</h2></div>
          <p>{busy ? 'Local run in progress.' : run ? `Last run · ${run.status}` : 'No local runs yet.'}</p>
        </section>
        <RecentRuns ready={connection.status==='connected'} />
      </aside>
    </div>
  </AnimatedContent>
}

function RecentRuns({ready}: {ready:boolean}) {
  const [runs,setRuns] = useState<Summary[] | null>()
  useEffect(() => {
    if (!ready) return
    const controller = new AbortController()
    agent<Summary[]>('runs',controller.signal).then((value) => {
      if (!controller.signal.aborted) setRuns(value.slice(0,4))
    },() => { if (!controller.signal.aborted) setRuns(null) })
    return () => controller.abort()
  },[ready])
  return <section className="inspector-section workspace-recent" data-vyn-reserved>
    <div className="section-heading"><h2>Recent agent runs</h2></div>
    {!ready || runs===null ? <p>History is unavailable.</p> : !runs ? <p role="status">Loading history…</p> : !runs.length ?
      <p>Your first Action Agent run will appear here.</p> :
      <ul>{runs.map((item) => <li key={item.id}><Link to={base + '/action-agent?run=' + encodeURIComponent(item.id)}>
        <strong>{item.instruction}</strong><small>{runLabel(item.status)}</small>
      </Link></li>)}</ul>}
  </section>
}

export function Workspace() {
  const { pathname } = useLocation()
  const [nav, setNav] = useState(false)
  const [collapsed, setCollapsed] = useState(false)
  const [searchOpen, setSearchOpen] = useState(false)
  const [syntheticDemo, setSyntheticDemo] = useState(false)
  const navToggle = useRef<HTMLButtonElement>(null)
  const firstNav = useRef<HTMLAnchorElement>(null)
  const { connection, model } = useLocal()
  const { selected: localModel } = useCommands()
  const slug = pathname.split('/')[2]
  const selected = modules.find(({ id }) => id === slug)
  const settings = slug === 'settings'
  const page = settings ? 'Settings' : selected?.name ?? (slug ? 'Page not found' : 'Overview')

  useEffect(() => {
    const controller = new AbortController()
    void fetch('/release/status', { signal: controller.signal }).then(async response => {
      if (response.ok) setSyntheticDemo((await response.json()).synthetic_demo === true)
    }).catch(() => {})
    return () => controller.abort()
  }, [])

  useEffect(() => {
    if (nav) firstNav.current?.focus()
  }, [nav])

  useEffect(() => {
    function openSearch(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase()==='k' && !event.altKey) {
        event.preventDefault()
        setSearchOpen(true)
      }
    }
    window.addEventListener('keydown',openSearch)
    return () => window.removeEventListener('keydown',openSearch)
  },[])

  function closeNav() {
    setNav(false)
    navToggle.current?.focus()
  }

  return <div className={`workspace ${collapsed ? 'workspace-collapsed' : ''}`}>
    {nav && <div className="drawer-scrim" onClick={closeNav} />}
    <aside className={`sidebar ${nav ? 'sidebar-open' : ''}`} data-vyn-reserved>
      <div className="sidebar-brand"><Brand /></div>
      <nav id="workspace-navigation" aria-label="Workspace" onClick={() => { if (nav) closeNav() }}
        onKeyDown={(event) => { if (event.key === 'Escape' && nav) { event.preventDefault(); closeNav() } }}>
        <div className="sidebar-overview"><NavLink ref={firstNav} to={base} end aria-label="Overview" title="Overview"><House size={16} /><span>Overview</span></NavLink></div>
        <div className="sidebar-scroll">
        {sections.map(({ name, ids }) => <div className="nav-group" key={name}><p>{name}</p>
          {ids.map((id) => {
            const module = modules.find((entry) => entry.id === id)!
            return <NavLink key={id} to={`${base}/${id}`} aria-label={module.name} title={module.name}><module.icon size={16} /><span>{module.name}</span></NavLink>
          })}
          {name === 'System' && <NavLink to={`${base}/settings`} aria-label="Settings" title="Settings"><Settings2 size={16} /><span>Settings</span></NavLink>}
        </div>)}
        </div>
      </nav>
      <Link to="/" className="sidebar-home" title="About ACTOVYN"><ArrowUpRight size={16} /><span>About ACTOVYN</span></Link>
    </aside>

    <div className="workspace-body">
      <a className="workspace-skip" href="#workspace-main">Skip to content</a>
      <header className="workspace-bar" data-vyn-reserved>
        <button ref={navToggle} className="icon-button workspace-toggle quiet" onClick={() => setNav(!nav)} aria-label={nav ? 'Close workspace navigation' : 'Open workspace navigation'} aria-expanded={nav} aria-controls="workspace-navigation">{nav ? <X size={19} /> : <Menu size={19} />}</button>
        <button className="icon-button collapse-toggle quiet" onClick={() => setCollapsed(!collapsed)} aria-controls="workspace-navigation" aria-expanded={!collapsed}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}>{collapsed ? <PanelLeft size={19} /> : <PanelLeftClose size={19} />}</button>
        <div className="breadcrumb"><Link to={base}>Workspace</Link><ChevronRight size={13} /><strong>{page}</strong></div>
        <div className="top-status">
          <button className="icon-button quiet workspace-search-trigger" aria-label="Search workspace" title="Search workspace (Ctrl+K)" onClick={() => setSearchOpen(true)}><Search size={17} /></button>
          <span className={`status ${connection.status}`} title={statusLabel(connection.status)}>
            <i /><span className="connection-label">{statusLabel(connection.status)}</span>
            <span className="connection-label-compact">{connection.status==='connected' ? 'Online' : connection.status==='loading' ? 'Checking' : 'Offline'}</span>
          </span>
          <Link to={`${base}/settings`} className="ai-status" title={localModel ? `${localModel} · ready locally` : modelLabel(model)}><Cpu size={15} /> {localModel ? 'Local AI ready' : 'AI runtime'}</Link>
          <Link to={`${base}/settings`} className="icon-button quiet" aria-label="Workspace settings"><Settings2 size={17} /></Link>
        </div>
      </header>
      <main className="workspace-main" id="workspace-main" tabIndex={-1} key={pathname}>
        {syntheticDemo && <p className="synthetic-notice" role="status">Synthetic demonstration · changes stay in this sample workspace.</p>}
        <Suspense fallback={<p role="status">Loading workspace tool…</p>}>
        {settings ? <Settings /> : slug === 'documents' || slug === 'memory' ? <Knowledge view={slug} /> :
          slug === 'meeting-flow' ? <MeetingFlow /> :
          slug === 'action-agent' ? <Suspense fallback={<p role="status">Loading Action Agent…</p>}><ActionAgent /></Suspense> :
          slug === 'smart-engine' ? <Suspense fallback={<p role="status">Loading Smart AI Engine…</p>}><SmartEngine /></Suspense> :
          slug === 'screen-coach' ? <Suspense fallback={<p role="status">Loading ScreenCoach…</p>}><ScreenCoach /></Suspense> :
          slug === 'github' || slug === 'architecture' ? <Repositories architecture={slug === 'architecture'} /> :
          slug === 'teach-once' ? <TeachOnce /> :
          slug === 'artifact-studio' ? <ArtifactStudio /> :
          slug ? <div className="page-heading"><h1>Page not found</h1><Link className="back-link" to={base}>Back to overview</Link></div> : <Overview />}
        </Suspense>
      </main>
    </div>
    {searchOpen && <WorkspaceSearch onClose={() => setSearchOpen(false)} />}
  </div>
}
