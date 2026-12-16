import { Moon } from 'lucide-react'
import type { MascotState } from './machine'
import type { Act } from './three/poses'
import { Stage, type Quality } from './three/Stage'

export const images = '/assets/mascot'

const motion: Partial<Record<MascotState, Act>> = {
  sleeping: 'sleeping', waking: 'waking', greeting: 'greeting', exploring: 'walking', observing: 'look',
  moving: 'walking', guiding: 'guiding', returning: 'walking', dragging: 'dragging', settling: 'landing',
  tumbling: 'tumbling', stretching: 'stretch', playful: 'playful', hovering: 'hover', attending: 'look',
}

export function VynCharacter({ state, quality, reduced, activity }: {
  state: MascotState; quality: Quality; reduced: boolean; activity?: Act
}) {
  const pose = state === 'sleeping' || state === 'greeting' || state === 'settling'
    ? 'happy' : state === 'guiding' ? 'guide' : 'idle'

  return <span className="vyn-render" aria-hidden="true">
    <span className="vyn-shadow" />
    <Stage act={activity ?? motion[state] ?? 'idle'} quality={quality} reduced={reduced} fallback={pose} />
    {state === 'sleeping' && !activity && <span className="vyn-dozing"><Moon size={11} /></span>}
  </span>
}
