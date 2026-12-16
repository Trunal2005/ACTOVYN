import { lazy, Suspense } from 'react'
import type { Act } from './poses'
import type { Demo } from './scene'

export const qualities = ['high', 'balanced', 'low', 'static'] as const
export type Quality = typeof qualities[number]
export type StageProps = {
  act: Act
  quality: Quality
  reduced?: boolean
  hero?: boolean
  yaw?: number
  zoom?: number
  demo?: Demo
  fallback?: 'idle' | 'guide' | 'happy'
}

const Renderer = lazy(() => import('./Renderer'))

export function StageFallback({ pose = 'idle', reason }: { pose?: StageProps['fallback']; reason: string }) {
  return <div className="vyn-stage-fallback" title={reason} data-fallback={reason}>
    <img src={`/assets/mascot/vyn-${pose}.webp`} alt="VYN character illustration" draggable={false} />
    {!reason.startsWith('Loading') && <small>{reason.startsWith('Static') ? 'Static VYN' : '3D unavailable'}</small>}
  </div>
}

export function Stage(props: StageProps) {
  const { quality, fallback } = props
  if (quality === 'static') return <StageFallback pose={fallback} reason="Static quality selected" />
  return <Suspense fallback={<StageFallback pose={fallback} reason="Loading VYN’s 3D renderer" />}><Renderer {...props} /></Suspense>
}
