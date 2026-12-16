import { useState } from 'react'
import { AudioLines, Braces, FileText, Workflow } from 'lucide-react'
import { usePreferences } from '../mascot/preferences'
import type { Act } from '../mascot/three/poses'
import type { Demo } from '../mascot/three/scene'
import { Stage } from '../mascot/three/Stage'
import { useCommands } from '../../services/commands'

const examples = [
  { id: 'Meetings', icon: AudioLines, act: 'greeting', yaw: -.26, title: 'Understand the conversation', text: 'Turn supplied meeting notes into structured action items.' },
  { id: 'Documents', icon: FileText, act: 'guiding', yaw: .29, title: 'Find what matters', text: 'Read, summarize and extract details from text you supply.' },
  { id: 'Code', icon: Braces, act: 'look', yaw: -.33, title: 'Explain the code', text: 'Get a local explanation for a snippet you paste.' },
  { id: 'Workflows', icon: Workflow, act: 'hover', yaw: .33, title: 'Plan the next action', text: 'Draft a plan or run a supported deterministic text tool.' },
] satisfies { id: Demo; icon: typeof AudioLines; act: Act; yaw: number; title: string; text: string }[]

export function AgentDemo() {
  const { reduced, quality, lowResource, mascot } = usePreferences()
  const { busy, phase } = useCommands()
  const [selected, select] = useState(0)
  const [engaged, engage] = useState(false)
  const active = examples[selected]

  return <section className="agent-demo" aria-label="Interactive VYN product demonstration">
    <div className="agent-scene" data-hero-stage
      onPointerMove={(event) => {
        if (reduced || event.pointerType !== 'mouse') return
        const rect = event.currentTarget.getBoundingClientRect()
        const fraction = (event.clientX - rect.left) / rect.width - .5
        event.currentTarget.style.setProperty('--hero-turn', String(fraction * .52))
      }}
      onPointerLeave={(event) => event.currentTarget.style.removeProperty('--hero-turn')}>
      <div className="demo-scene-caption"><span /> VYN<span className="demo-caption-divider" /> Product illustration</div>
      <Stage hero act={engaged ? active.act : 'idle'} yaw={engaged ? active.yaw : -.13} demo={active.id}
        quality={!mascot ? 'static' : (lowResource || busy || phase !== 'idle') && quality !== 'static' ? 'low' : quality} reduced={reduced} />
    </div>
    <div className="demo-console">
      <div role="group" aria-label="Explore VYN capabilities" className="demo-options">
        {examples.map(({ id, icon: Icon }, index) => <button key={id} type="button" aria-pressed={index === selected}
          onClick={() => { select(index); engage(true) }}><Icon size={16} />{id}</button>)}
      </div>
      <div className="demo-detail" aria-live="polite"><strong>{active.title}</strong><span>{active.text}</span></div>
    </div>
  </section>
}
