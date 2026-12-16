import { useEffect, useState } from 'react'

type ModelPhase = 'predicting'|'completed'|'failed'
const channel='actovyn:intent-model-activity'

export function publishModelActivity(phase:ModelPhase|null) {
  window.dispatchEvent(new CustomEvent(channel,{detail:phase}))
}

export function useModelActivity(enabled:boolean) {
  const [phase,setPhase]=useState<ModelPhase|null>(null)
  useEffect(()=>{
    if (!enabled) {setPhase(null); return}
    const update=(event:Event)=>setPhase((event as CustomEvent<ModelPhase|null>).detail)
    window.addEventListener(channel,update)
    return ()=>window.removeEventListener(channel,update)
  },[enabled])
  return enabled ? phase : null
}
