export type Collection = { id: string; name: string; description: string; source_count: number }
export type Source = {
  id: string; name: string; kind: string; status: string; warning: string | null; version: number; current: boolean
  bytes: number; chunk_count: number; vector_count: number; created_at: string; job_id: string | null
  page_count: number | null; processed_ms: number | null
  digest: string; note: string | null; origin: string | null
}
export type Evidence = {
  evidence_id: string; source_id: string; source_version: number; source_type: string; collection_id: string
  display_name: string; location: Record<string, string | number>; excerpt: string; content_hash: string; extraction_method: string
}
export type Strategy = 'auto' | 'keyword' | 'semantic' | 'hybrid'
export type Result = {
  answer?: string; status?: 'answered' | 'partial' | 'insufficient_evidence' | 'conflicting'
  evidence?: Evidence[]; citations?: { evidence: Evidence; quote: string }[]
  strategy: Strategy; warning: string | null; retrieval_ms: number; generation_ms?: number; context_shortened?: boolean
}
export type Job = { status: string; progress: number; warning: string | null }
export type Readiness = {
  keyword_engine: string; embedding_ready: boolean; semantic_model: string; vectors: number; chunks: number;
  ocr_available: boolean; database_bytes: number
}
export const runningStates = new Set(['queued', 'extracting', 'chunking', 'keyword_indexing', 'embedding'])

export async function knowledge<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`/api/v1/${path}`, {
    ...options, signal: options.signal ?? AbortSignal.timeout(105_000),
  })
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    const message = typeof error?.detail === 'string' ? error.detail : error?.detail?.message
    throw new Error(typeof message === 'string' ? message : `Local knowledge request failed (${response.status}).`)
  }
  return (response.status === 204 ? undefined : await response.json()) as T
}

export const jsonRequest = (method: 'POST' | 'PATCH', data: object): RequestInit => ({
  method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data),
})

export function scoped(path: string, collection: string, extra: Record<string, string> = {}) {
  return `${path}?${new URLSearchParams({ collection, ...extra })}`
}

export function formatLocation(location: Evidence['location']) {
  return Object.entries(location).filter(([, value]) => value !== '')
    .map(([key, value]) => `${key.replaceAll('_', ' ')} ${value}`).join(' · ') || 'Source text'
}
