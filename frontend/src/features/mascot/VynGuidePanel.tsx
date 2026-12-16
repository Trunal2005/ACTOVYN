import { useEffect, useLayoutEffect, useState, type RefObject } from 'react'
import { ArrowRight, Compass, Cpu, Moon, RotateCcw, Settings2, X } from 'lucide-react'
import { modelLabel, useLocal } from '../../services/local'
import { useCommands } from '../../services/commands'
import { overlap } from './autonomy'
import { findGuide } from './guides'
import { images } from './VynCharacter'
import { VynAsk } from './VynAsk'

export function VynGuidePanel({ panel, character, target, arrived, workspace, guide, choose, dismiss, sleep }: {
  panel: RefObject<HTMLElement | null>
  character: RefObject<HTMLDivElement | null>
  target: HTMLElement | null
  arrived: boolean
  workspace: boolean
  guide: ReturnType<typeof findGuide>
  choose: (id: string) => void
  dismiss: () => void
  sleep: () => void
}) {
  const { connection, model } = useLocal()
  const { selected } = useCommands()
  const [ask, setAsk] = useState(false)

  useEffect(() => {
    if (guide) setAsk(false)
  }, [guide])

  useLayoutEffect(() => {
    function place() {
      const node = panel.current
      const anchor = character.current?.getBoundingClientRect()
      if (!node || !anchor) return
      const margin = 14
      const size = { width: node.offsetWidth, height: node.offsetHeight }
      const protectedRect = target?.getBoundingClientRect()
      const reserved = Array.from(document.querySelectorAll('[data-vyn-reserved], .tool-row, .hero-actions'))
        .map((element) => element.getBoundingClientRect()).filter(({ width, height }) => width && height)
      const preferred = [
        { x: anchor.left - size.width - 14, y: anchor.bottom - size.height },
        { x: anchor.right + 14, y: anchor.bottom - size.height },
        { x: anchor.right - size.width, y: anchor.top - size.height - 12 },
        { x: anchor.right - size.width, y: anchor.bottom + 12 },
        { x: anchor.left - size.width - 14, y: anchor.top + 36 },
        { x: anchor.right + 14, y: anchor.top + 36 },
        { x: innerWidth - size.width - margin, y: innerHeight - size.height - margin },
        { x: margin, y: margin },
        { x: innerWidth - size.width - margin, y: margin },
      ].map(({ x, y }) => ({
        x: Math.max(margin, Math.min(innerWidth - size.width - margin, x)),
        y: Math.max(margin, Math.min(innerHeight - size.height - margin, y)),
      }))
      const cost = (point: typeof preferred[number]) =>
        2 * overlap(point, size.width, size.height, anchor) +
        (protectedRect ? 8 * overlap(point, size.width, size.height, protectedRect) : 0) +
        reserved.reduce((sum, region) => sum + overlap(point, size.width, size.height, region), 0)
      const spot = preferred.reduce((best, candidate) => cost(candidate) < cost(best) ? candidate : best)
      node.style.left = `${spot.x}px`
      node.style.top = `${spot.y}px`
    }
    place()
    const sizing = new ResizeObserver(place)
    if (panel.current) sizing.observe(panel.current)
    window.addEventListener('resize', place)
    window.addEventListener('scroll', place, { passive: true })
    return () => {
      sizing.disconnect()
      window.removeEventListener('resize', place)
      window.removeEventListener('scroll', place)
    }
  }, [arrived, ask, character, guide, panel, target])

  return <section ref={panel} id="vyn-guide-panel" className="vyn-panel" role="region" tabIndex={-1} aria-labelledby="vyn-title">
    <header><span className="guide-avatar"><img src={`${images}/vyn-happy.webp`} alt="" /></span>
      <div><h2 id="vyn-title">VYN</h2><span>Local companion</span></div>
      <button className="icon-button quiet" onClick={dismiss} aria-label="Close VYN guide"><X size={18} /></button>
    </header>
    <div className="guide-mode" role="group" aria-label="VYN mode">
      <button type="button" aria-pressed={!ask} onClick={() => setAsk(false)}>Local guide</button>
      <button type="button" aria-pressed={ask} onClick={() => setAsk(true)}>Local AI</button>
    </div>
    {ask ? <VynAsk /> : <>
    <div className="vyn-explanation" aria-live="polite">
      {guide ? <><strong>{guide.title}</strong>{guide.availability === 'planned' && <span className="planned-pill">Planned</span>}<p>{guide.description}</p>
        {guide.id === 'system' && <p>{connection.status === 'connected' ? 'Backend connected.' : connection.status === 'loading' ? 'Checking backend.' : 'Backend disconnected.'} {selected ? `${selected} is ready on the local service` : modelLabel(model)}.</p>}</>
        : <><strong>Where to?</strong><p>Pick a destination and I’ll show you around.</p></>}
    </div>
    <div className="vyn-actions">
      <button onClick={() => choose(workspace ? 'modules' : 'launch')}><Compass size={15} /> Show me around</button>
      <button onClick={() => choose(workspace ? 'meeting-flow' : 'launch')}><ArrowRight size={15} /> {workspace ? 'Explore MeetingFlow' : 'Find the workspace'}</button>
      <button onClick={() => choose('system')}><Cpu size={15} /> Local system</button>
      <button onClick={() => choose('settings')}><Settings2 size={15} /> Mascot settings</button>
    </div>
    </>}
    <footer>
      <button onClick={dismiss}><RotateCcw size={14} /> Return to dock</button>
      <button onClick={sleep}><Moon size={14} /> Let VYN sleep</button>
    </footer>
  </section>
}
