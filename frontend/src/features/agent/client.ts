import { useEffect, useState } from 'react'
import { knowledge } from '../knowledge/client'
import type { Evidence } from '../knowledge/client'
import type { Act } from '../mascot/three/poses'

export type Scope = {
  collection: string; meeting: string; task: string; transcript_version: number
  repo: string; snapshot: string; source: string | null
}
export type Summary = { id: string; status: string; instruction: string; updated_at: string }
export type Source = { repo: string; snapshot: string; path: string; line: number; symbol: string | null; digest: string }
export type Preview = {
  operation: 'create' | 'update'; target: string; title: string; description: string; source: Source
  task: { title: string; meeting_title: string; evidence_id: string; quote: string }
}
export type Batch = { kind: 'batch'; drafts: Preview[]; selected: string[]; unresolved: Record<string,string> }
export type Memory = { kind: 'memory'; title: string; text: string; evidence: Evidence; related: { id:string; title:string; text:string; origin:string; match:string }[] }
export type Report = {
  kind: 'report'; title: string; findings: Evidence[]; meeting_findings: Evidence[]
  relationships: { source:string; target:string; line:number; excerpt:string; depth:number; kind:string }[]
  notes: string[]; missing: string[]; cycles: string[][]
}
export type WriteResult = { kind: 'memory_saved' | 'drafts_saved'; memory_id: string | null; memory: Memory | null; drafts: { draft_id:string; preview:Preview }[] }
export type Run = Summary & {
  context: Partial<Scope> & { workflow?:string; route?:string }; error: string | null; payload_hash: string | null; preview: Preview | Batch | Memory | null
  plan: { revision: number; steps: { step_id: number; tool: string; depends_on: number[] }[] } | null
  steps: { step_id: number; status: string; elapsed_ms: number | null }[]
  result: { draft_id: string; meeting: string; transcript_version: number } | Report | WriteResult | null
  model_calls: number; planning_ms: number | null
}
export type Capability = { id:string; name:string; required:string[]; optional:string[]; tools:string[]; approval_required:boolean; direct_ready:boolean; model_ready:boolean }
export type Diagnostics = {
  checked_at:string; active:number; awaiting_approval:number; active_limit:number; preview_limit:number
  model:{ ready:boolean; reachable:boolean; context_tokens:number; models:{ name:string; quantization:string; bytes:number }[] }
  workflows:Capability[]
  metrics:{ route:string; samples:number; completed:number; model_calls:number; median_active_ms:number|null; median_planning_ms:number|null }[]
}
export type AgentEvent = { seq: number; status: string; at: string; message: string }
export const activeStatuses = new Set(['created', 'planning', 'validating', 'running', 'executing', 'verifying'])
export const statusLabel = (status: string) => status.replaceAll('_', ' ')

export function mergeEvents(previous: AgentEvent[], incoming: AgentEvent[]) {
  const events = new Map(previous.map((event) => [event.seq, event]))
  for (const event of incoming) {
    if (!events.has(event.seq)) events.set(event.seq,event)
  }
  return Array.from(events.values()).sort((first,second) => first.seq-second.seq)
}

export function agent<T>(path: string, signal?: AbortSignal) {
  return knowledge<T>(`agent/${path}`, { signal })
}

export function mutate<T>(path: string, payload: object) {
  return knowledge<T>(`agent/${path}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Actovyn-Agent': '1' },
    body: JSON.stringify(payload),
  })
}

export function useAgentActivity(enabled: boolean) {
  const [signal, setSignal] = useState<{ working: boolean; phase?: string; act?: Act }>({ working: false })
  useEffect(() => {
    if (!enabled) return
    const controller = new AbortController()
    let poll: number
    let previous = ''
    let settle: number
    async function refresh() {
      try {
        const current = await agent<{ id: string; status: string } | null>('activity',
          AbortSignal.any([controller.signal, AbortSignal.timeout(3000)]))
        if (!current || controller.signal.aborted) return
        const phase = current.status
        const key = `${current.id}/${phase}`
        if (key === previous) return
        clearTimeout(settle)
        if (activeStatuses.has(phase)) {
          setSignal({ working: true, phase, act: phase === 'planning' || phase === 'validating' ? 'thinking' : 'working' })
        } else if (phase === 'awaiting_approval') {
          setSignal({ working: false, phase, act: 'look' })
        } else if (previous && phase === 'completed') {
          setSignal({ working: false, phase, act: 'success' })
          settle = window.setTimeout(() => setSignal({ working: false }), 1800)
        } else if (previous && (phase === 'failed' || phase === 'partial' || phase === 'interrupted')) {
          setSignal({ working: false, phase, act: 'error' })
          settle = window.setTimeout(() => setSignal({ working: false }), 1800)
        } else {
          setSignal({ working: false })
        }
        previous = key
      } catch {
        if (!controller.signal.aborted) { setSignal({ working: false }); previous = '' }
      } finally {
        if (!controller.signal.aborted) poll = window.setTimeout(refresh, 850)
      }
    }
    void refresh()
    return () => { controller.abort(); clearTimeout(poll); clearTimeout(settle); setSignal({ working: false }) }
  }, [enabled])
  return signal
}
