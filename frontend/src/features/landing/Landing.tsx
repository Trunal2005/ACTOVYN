import { useRef, useState } from 'react'
import { ArrowDownRight, ArrowRight, ChevronRight, Fingerprint, Menu, Play, ShieldCheck, Terminal, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Brand } from '../../components/Brand'
import { LocalDialog } from '../../components/LocalDialog'
import BlurText from '../../components/react-bits/BlurText'
import { usePreferences } from '../mascot/preferences'
import { modules } from '../workspace/modules'
import { AgentDemo } from './AgentDemo'
import './agent-demo.css'

const content = {
  Capabilities: 'Ask questions against selected sources, interpret screen text, review meeting tasks and prepare local changes for approval.',
  'How it works': 'Choose a task mode and run it through an installed local model. VYN can guide you to workspace controls and show when a real request is active.',
  Privacy: 'Preferences, drafts and the latest response stay in this browser. Inference is restricted to ACTOVYN’s loopback Ollama service.',
  Documentation: 'The local API documents health, eligible models, inference runs and deterministic tools.',
} as const
type Topic = keyof typeof content

export function Landing() {
  const [topic, setTopic] = useState<Topic | null>(null)
  const [menu, setMenu] = useState(false)
  const toggle = useRef<HTMLButtonElement>(null)
  const { reduced } = usePreferences()

  return <div className="landing">
    <header className="landing-header" data-vyn-reserved>
      <Brand />
      <nav id="landing-navigation" className={`landing-nav ${menu ? 'nav-open' : ''}`} aria-label="Product"
        onKeyDown={(event) => {
          if (event.key === 'Escape' && menu) {
            event.preventDefault()
            setMenu(false)
            toggle.current?.focus()
          }
        }}>
        {(Object.keys(content) as Topic[]).map((item) => <button key={item} onClick={() => setTopic(item)}>{item}</button>)}
      </nav>
      <Link to="/workspace" className="button button-outline desktop-launch">Open workspace <ArrowDownRight size={16} /></Link>
      <button ref={toggle} className="icon-button nav-toggle" aria-label={menu ? 'Close navigation' : 'Open navigation'}
        aria-expanded={menu} aria-controls="landing-navigation" onClick={() => setMenu(!menu)}>
        {menu ? <X size={20} /> : <Menu size={20} />}
      </button>
    </header>

    <main className="landing-main">
      <section className="hero agent-hero" aria-labelledby="hero-title">
        <div className="hero-copy">
          <div className="hero-badge"><i /> Beyond Answers. Into Action.</div>
          <h1 id="hero-title" className="entrance">Your local AI.<em>{reduced ? 'In motion.' :
              <BlurText text="In motion." trigger="load" delay={45} blur={2} distance={5} stepDuration={.18} />}</em>
          </h1>
          <p className="hero-description entrance">A local-first AI workspace for documents, meetings, code and screen evidence. Find answers with sources, review proposed actions, and use VYN to find your way.</p>
          <div className="hero-actions entrance">
            <Link data-vyn-guide="launch" className="button button-primary" to="/workspace">Launch workspace <ArrowRight size={17} /></Link>
            <Link className="button button-outline" to="/demo"><Play size={15} aria-hidden="true" /> Watch demo</Link>
            <button className="button button-outline" onClick={() => setTopic('Capabilities')}>Explore capabilities <ChevronRight size={16} /></button>
          </div>
        </div>

        <AgentDemo />
      </section>
      <section className="trust-row agent-trust" aria-label="ACTOVYN principles">
        <span data-vyn-reserved><ShieldCheck size={16} /> Local-first by design</span>
        <span data-vyn-reserved><Terminal size={16} /> Zero paid dependencies</span>
        <span data-vyn-reserved><Fingerprint size={16} /> Human-controlled execution</span>
      </section>
    </main>

    {topic && <LocalDialog title={topic} onClose={() => setTopic(null)}>
      <p>{content[topic]}</p>
      {topic === 'Capabilities' && <ul className="dialog-modules">{modules.map(({ id, name }) =>
        <li key={id}><Link to={`/workspace/${id}`}>{name}<ChevronRight size={15} aria-hidden /></Link></li>)}</ul>}
      {topic === 'Documentation' ? <a className="button button-outline" href="/docs">Open local API docs <ArrowRight size={16} /></a>
        : <Link className="button button-primary" to="/workspace">Launch workspace <ArrowRight size={16} /></Link>}
    </LocalDialog>}
  </div>
}
