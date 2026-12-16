import { afterEach, describe, expect, it, vi } from 'vitest'
import { checkHealth, modelLabel } from '../src/services/local'

afterEach(() => vi.unstubAllGlobals())

describe('local services', () => {
  it('checks the real health route before marking the app connected', async () => {
    const request = vi.fn().mockResolvedValue(Response.json({ status: 'ok', name: 'ACTOVYN', version: '0.1.0' }))
    vi.stubGlobal('fetch', request)
    expect(await checkHealth(new AbortController().signal)).toMatchObject({ status: 'connected' })
    expect(request).toHaveBeenCalledWith('/api/v1/health', expect.any(Object))
  })

  it('reports transport failures and unexpected payloads as disconnected', async () => {
    const signal = new AbortController().signal
    const request = vi.fn().mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce(Response.json({ status: 'ok' }))
    vi.stubGlobal('fetch', request)
    expect(await checkHealth(signal)).toEqual({ status: 'disconnected' })
    expect(await checkHealth(signal)).toEqual({ status: 'disconnected' })
  })

  it('distinguishes model readiness from reachability', () => {
    expect(modelLabel({ installed: true, reachable: true, checked: true, model_readiness_checked: false })).toContain('models unchecked')
    expect(modelLabel(null)).toContain('unknown')
  })
})
