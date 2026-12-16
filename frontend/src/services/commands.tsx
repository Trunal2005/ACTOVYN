import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { usePreferences } from '../features/mascot/preferences'
import { useLocal } from './local'

export type Mode = 'text' | 'extract' | 'tool'
type Model = { name: string; digest: string; quantization: string; bytes: number }
type Inventory = { reachable: boolean; ready: boolean; default: string | null; context_tokens: number; output_tokens: number; models: Model[] }
export type Benchmark = { model: string; condition: 'baseline' | 'balanced'; cases: number; passed: number; median_seconds: number | null }
type Action = { task: string; owner: string | null; deadline: string | null; evidence: string }
type Tool = { tool: string; values: Record<string, string | number> }
type Metrics = { total_ms: number | null; load_ms: number | null; tokens_per_second: number | null }
type Run = {
  id: string; model: string; mode: Mode; status: 'accepted' | 'working' | 'completed' | 'error' | 'cancelled'
  text: string | null; error: string | null; extraction: { items: Action[] } | null; tool: Tool | null; metrics: Metrics | null
}
type Phase = 'idle' | 'accepted' | 'working' | 'complete' | 'verified' | 'error'
type State = {
  inventory: Inventory | null; selected: string; refresh: () => void
  benchmarks: Benchmark[]
  run: Run | null; error: string; busy: boolean; phase: Phase; canCancel: boolean
  submit: (prompt: string, mode: Mode, context?: string) => Promise<void>
  countWords: (text: string) => Promise<void>
  cancel: () => Promise<void>; clear: () => void
}
const lastResultKey = 'actovyn.ai.last-result.v1'
const context = createContext<State | null>(null)

async function api<T>(path: string, signal: AbortSignal, body?: object): Promise<T> {
  const response = await fetch(`/api/v1/${path}`, {
    method: body ? 'POST' : 'GET', headers: { Accept: 'application/json', ...(body ? { 'Content-Type': 'application/json' } : {}) },
    cache: 'no-store', signal: AbortSignal.any([signal, AbortSignal.timeout(7_000)]),
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new Error(typeof error?.detail === 'string' ? error.detail : 'The local service could not accept this request.')
  }
  return response.json() as Promise<T>
}

function savedResult(): Run | null {
  try {
    const result = JSON.parse(localStorage.getItem(lastResultKey) ?? 'null')
    return result?.status === 'completed' && typeof result.model === 'string' ? result : null
  } catch {
    return null
  }
}

function remember(run: Run) {
  try { localStorage.setItem(lastResultKey, JSON.stringify(run)) } catch { /* Storage may be unavailable. */ }
}

export function CommandsProvider({ children }: { children: ReactNode }) {
  const { connection } = useLocal()
  const { model } = usePreferences()
  const [inventory, setInventory] = useState<Inventory | null>(null)
  const [benchmarks, setBenchmarks] = useState<Benchmark[]>([])
  const [revision, setRevision] = useState(0)
  const [run, setRun] = useState(savedResult)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [phase, setPhase] = useState<Phase>('idle')
  const active = useRef<{ controller: AbortController; id?: string } | null>(null)
  const selected = inventory?.models.find((entry) => entry.name === model)?.name ?? inventory?.default ?? ''

  const refresh = useCallback(() => setRevision((previous) => previous + 1), [])
  useEffect(() => {
    if (connection.status !== 'connected') {
      setInventory(null)
      return
    }
    const controller = new AbortController()
    api<Inventory>('models', controller.signal).then(setInventory, () => { if (!controller.signal.aborted) setInventory(null) })
    api<Benchmark[]>('models/benchmarks', controller.signal).then(setBenchmarks, () => { if (!controller.signal.aborted) setBenchmarks([]) })
    return () => controller.abort()
  }, [connection.status, revision])

  useEffect(() => () => active.current?.controller.abort(), [])
  useEffect(() => {
    if (!['complete', 'verified', 'error'].includes(phase)) return
    const timer = window.setTimeout(() => setPhase('idle'), 1650)
    return () => clearTimeout(timer)
  }, [phase])

  const submit = async (prompt: string, mode: Mode, commandContext = '') => {
    if (active.current || !selected || !prompt.trim()) return
    const controller = new AbortController()
    const pending: { controller: AbortController; id?: string } = { controller }
    active.current = pending
    setBusy(true)
    setError('')
    setRun(null)
    setPhase('accepted')
    try {
      const args = { model: selected, prompt, mode, context: commandContext }
      let next = await api<Run>('ai/runs', controller.signal, args)
      pending.id = next.id
      setRun(next)
      while (next.status === 'accepted' || next.status === 'working') {
        if (next.status === 'working') setPhase('working')
        await new Promise<void>((resolve) => setTimeout(resolve, 375))
        next = await api<Run>(`ai/runs/${next.id}`, controller.signal)
      }
      setRun(next)
      if (next.status === 'completed') {
        setPhase(next.extraction || next.tool ? 'verified' : 'complete')
        remember(next)
      } else if (next.status === 'error') {
        setError(next.error ?? 'The local run failed.')
        setPhase('error')
      } else setPhase('idle')
    } catch (failure) {
      if (!controller.signal.aborted) {
        setError(failure instanceof Error ? failure.message : 'Local inference failed.')
        setPhase('error')
      }
    } finally {
      if (active.current === pending) {
        active.current = null
        setBusy(false)
      }
    }
  }

  const countWords = async (text: string) => {
    if (active.current || !text.trim()) return
    const controller = new AbortController()
    const pending = { controller }
    active.current = pending
    setBusy(true)
    setError('')
    setRun(null)
    setPhase('working')
    try {
      const tool = await api<Tool>('ai/tools', controller.signal, { tool: 'word_count', text })
      const next: Run = { id: crypto.randomUUID(), model: 'ACTOVYN tools', mode: 'tool', status: 'completed',
        text: null, error: null, extraction: null, metrics: null, tool }
      setRun(next)
      setPhase('verified')
      remember(next)
    } catch (failure) {
      if (!controller.signal.aborted) {
        setError(failure instanceof Error ? failure.message : 'Word count failed.')
        setPhase('error')
      }
    } finally {
      active.current = null
      setBusy(false)
    }
  }

  const cancel = async () => {
    const id = active.current?.id
    if (!id) return
    try {
      await api<Run>(`ai/runs/${id}/cancel`, new AbortController().signal, {})
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Unable to cancel the local run.')
    }
  }

  const clear = () => {
    if (active.current) return
    setRun(null)
    setError('')
    try { localStorage.removeItem(lastResultKey) } catch { /* Storage may be unavailable. */ }
  }

  return <context.Provider value={{ inventory, selected, refresh, benchmarks, run, error, busy, phase, canCancel: !!active.current?.id, submit, countWords, cancel, clear }}>
    {children}
  </context.Provider>
}

export function useCommands() {
  const controls = useContext(context)
  if (!controls) throw new Error('CommandsProvider is required')
  return controls
}
