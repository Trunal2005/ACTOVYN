import { useEffect, useState } from 'react'

export type ArtifactPhase = 'drafting' | 'exporting' | 'completed' | 'failed'
const eventName='actovyn:artifact-activity'

export function publishArtifactActivity(phase:ArtifactPhase|null) {
  window.dispatchEvent(new CustomEvent(eventName,{detail:phase}))
}

export function useArtifactActivity(enabled:boolean) {
  const [phase,setPhase]=useState<ArtifactPhase|null>(null)
  useEffect(() => {
    if (!enabled) {setPhase(null); return}
    const listener=(event:Event) => setPhase((event as CustomEvent<ArtifactPhase|null>).detail)
    window.addEventListener(eventName,listener)
    return () => window.removeEventListener(eventName,listener)
  },[enabled])
  return enabled ? phase : null
}
