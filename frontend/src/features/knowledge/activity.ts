import { useEffect, useState } from 'react'
import type { Act } from '../mascot/three/poses'
import { knowledge } from './client'

type Activity = { state: string | null; active: number; last_id: string | null }

export function useKnowledgeActivity(enabled: boolean) {
  const [signal, setSignal] = useState<{ working: boolean; phase?: string; act?: Act }>({ working: false })
  useEffect(() => {
    if (!enabled) return
    const abort = new AbortController()
    let signature: string | null = null
    let poll: number
    let settle: number
    async function update() {
      try {
        const result = await knowledge<Activity>('knowledge/activity', { signal: AbortSignal.any([abort.signal, AbortSignal.timeout(3200)]) })
        if (abort.signal.aborted) return
        const key = `${result.last_id}/${result.state}`
        if (result.active) {
          clearTimeout(settle)
          setSignal({ working: true, phase: result.state ?? 'indexing', act: result.state === 'retrieving' ? 'thinking' : 'working' })
        } else if (signature !== null && key !== signature) {
          clearTimeout(settle)
          const act = result.state === 'failed' ? 'error' : ['ready', 'answered', 'partial', 'conflicting'].includes(result.state ?? '') ? 'greeting' : undefined
          setSignal({ working: false, phase: result.state ?? undefined, act })
          settle = window.setTimeout(() => setSignal({ working: false }), 1500)
        }
        signature = key
      } catch {
        if (!abort.signal.aborted) setSignal({ working: false })
      } finally {
        if (!abort.signal.aborted) poll = window.setTimeout(update, 1450)
      }
    }
    void update()
    return () => { abort.abort(); clearTimeout(poll); clearTimeout(settle); setSignal({ working: false }) }
  }, [enabled])
  return signal
}
