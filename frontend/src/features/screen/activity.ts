import { useEffect, useState } from 'react'

export type ScreenPhase = 'capturing' | 'recognizing' | 'analyzing' | 'sharing' | 'paused' | 'completed' | 'cancelled' | 'failed'
const eventName = 'actovyn:screen-activity'

export function publishScreenPhase(phase: ScreenPhase | null) {
  window.dispatchEvent(new CustomEvent<ScreenPhase | null>(eventName,{detail:phase}))
}

export function useScreenActivity(enabled: boolean) {
  const [phase,setPhase] = useState<ScreenPhase | null>(null)
  useEffect(() => {
    if (!enabled) { setPhase(null); return }
    const update = (event: Event) => setPhase((event as CustomEvent<ScreenPhase | null>).detail)
    window.addEventListener(eventName,update)
    return () => window.removeEventListener(eventName,update)
  },[enabled])
  return enabled ? phase : null
}
