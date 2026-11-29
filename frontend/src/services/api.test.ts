import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, deleteHistory, explain, getHealth, saveAnalysis } from './api'

function mockFetch(impl: (url: string, init?: RequestInit) => Promise<Response>) {
  const spy = vi.fn(impl)
  vi.stubGlobal('fetch', spy)
  return spy
}

const json = (status: number, body: unknown) =>
  Promise.resolve(new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }))

afterEach(() => vi.unstubAllGlobals())

describe('api client', () => {
  it('calls only the local backend and returns parsed JSON', async () => {
    const spy = mockFetch(() => json(200, { status: 'ok', ollama: 'ok', model: 'ok' }))
    const health = await getHealth()
    expect(health.model).toBe('ok')
    expect(spy.mock.calls[0][0]).toBe('http://127.0.0.1:8000/api/health')
  })

  it('turns a network failure into a clear error', async () => {
    mockFetch(() => Promise.reject(new TypeError('Failed to fetch')))
    await expect(getHealth()).rejects.toMatchObject({ name: 'ApiError', code: 'network' })
  })

  it('turns an abort into a timeout error', async () => {
    mockFetch(() => Promise.reject(new DOMException('aborted', 'AbortError')))
    await expect(getHealth()).rejects.toMatchObject({ code: 'timeout' })
  })

  it('maps FastAPI 422 validation errors to field messages', async () => {
    mockFetch(() => json(422, { detail: [{ loc: ['body', 'description'], msg: 'String should have at most 20000 characters' }] }))
    const err = await explain({ description: 'x' }).catch((e: unknown) => e)
    expect(err).toBeInstanceOf(ApiError)
    expect((err as ApiError).code).toBe('invalid_input')
    expect((err as ApiError).fields.description).toContain('at most')
  })

  it('keeps the backend error code for 503 responses', async () => {
    mockFetch(() => json(503, { detail: { code: 'model_missing', message: 'The trained model file was not found.' } }))
    await expect(explain({ description: 'x' })).rejects.toMatchObject({ status: 503, code: 'model_missing' })
  })

  it('handles an HTML or empty error body without crashing', async () => {
    mockFetch(() => Promise.resolve(new Response('<html>oops</html>', { status: 500 })))
    await expect(getHealth()).rejects.toMatchObject({ status: 500, code: 'error' })
  })

  it('treats 204 as success without a body', async () => {
    mockFetch(() => Promise.resolve(new Response(null, { status: 204 })))
    await expect(deleteHistory(3)).resolves.toBeUndefined()
  })

  it('sends explicit consent when saving and the DELETE method when deleting', async () => {
    const spy = mockFetch((_url, init) => (init?.method === 'DELETE' ? Promise.resolve(new Response(null, { status: 204 })) : json(201, { id: 1, created_at: 'x' })))
    await saveAnalysis({ title: 't', description: 'd' }, null)
    const body = JSON.parse(String(spy.mock.calls[0][1]?.body))
    expect(body).toMatchObject({ title: 't', description: 'd', consent: true, explanation: null })
    await deleteHistory(7)
    expect(spy.mock.calls[1][1]?.method).toBe('DELETE')
    expect(spy.mock.calls[1][0]).toBe('http://127.0.0.1:8000/api/history/7')
  })
})
