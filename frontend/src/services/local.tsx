import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'

type Health = { status: 'ok'; name: string; version: string; timestamp: string }
type ModelStatus = { installed: boolean; reachable: boolean; checked: boolean; model_readiness_checked: boolean }
type SystemInfo = { os: string; release: string; logical_cores: number | null; memory_gib: number | null }
type Connection = { status: 'loading' | 'disconnected' } | { status: 'connected'; health: Health }
type LocalState = { connection: Connection; model: ModelStatus | null; system: SystemInfo | null; retry: () => void }

const LocalContext = createContext<LocalState | null>(null)

async function get<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(`/api/v1/${path}`, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(2800)]),
    headers: { Accept: 'application/json' },
  })
  if (!response.ok) throw new Error(`Local request failed (${response.status})`)
  return response.json() as Promise<T>
}

export async function checkHealth(signal: AbortSignal): Promise<Connection> {
  try {
    const health = await get<Health>('health', signal)
    if (health.status !== 'ok' || health.name !== 'ACTOVYN' || typeof health.version !== 'string') {
      throw new Error('Unexpected health response')
    }
    return { status: 'connected', health }
  } catch {
    return { status: 'disconnected' }
  }
}

export function LocalProvider({ children }: { children: ReactNode }) {
  const [revision, setRevision] = useState(0)
  const [connection, setConnection] = useState<Connection>({ status: 'loading' })
  const [model, setModel] = useState<ModelStatus | null>(null)
  const [system, setSystem] = useState<SystemInfo | null>(null)
  const retry = useCallback(() => {
    setConnection({ status: 'loading' })
    setModel(null)
    setSystem(null)
    setRevision((value) => value + 1)
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    const signal = controller.signal
    async function refresh() {
      const health = await checkHealth(signal)
      if (signal.aborted) return
      setConnection(health)
      if (health.status !== 'connected') return
      const [modelResult, systemResult] = await Promise.allSettled([
        get<ModelStatus>('models/status', signal), get<SystemInfo>('system/info', signal),
      ])
      if (signal.aborted) return
      if (modelResult.status === 'fulfilled') setModel(modelResult.value)
      if (systemResult.status === 'fulfilled') setSystem(systemResult.value)
    }
    void refresh()
    return () => controller.abort()
  }, [revision])

  return <LocalContext.Provider value={{ connection, model, system, retry }}>{children}</LocalContext.Provider>
}

export function useLocal() {
  const state = useContext(LocalContext)
  if (!state) throw new Error('LocalProvider is required')
  return state
}

export function modelLabel(model: ModelStatus | null) {
  if (!model?.checked) return 'Runtime status unknown'
  if (model.reachable) return 'Ollama reachable · models unchecked'
  return model.installed ? 'Ollama installed · unreachable' : 'Ollama unavailable'
}
