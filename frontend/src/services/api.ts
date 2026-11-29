import type {
  AdFields,
  AnalyzeResponse,
  ExplainResponse,
  Explanation,
  FeedbackRequest,
  Health,
  HistoryList,
  HistoryRecord,
  ModelInfoResponse,
  SavedRef,
} from '../types/api'

// The browser only ever talks to the local FastAPI backend, never to Ollama or the internet.
const BASE: string = import.meta.env.VITE_API_BASE ?? 'http://127.0.0.1:8000'

const SHORT_TIMEOUT_MS = 15_000
const EXPLAIN_TIMEOUT_MS = 150_000 // the backend allows Ollama up to 120 s

export class ApiError extends Error {
  status: number
  code: string
  fields: Record<string, string>

  constructor(status: number, code: string, message: string, fields: Record<string, string> = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.fields = fields
  }
}

interface ValidationItem {
  loc?: (string | number)[]
  msg?: string
}

function toApiError(status: number, body: unknown): ApiError {
  const detail = (body as { detail?: unknown } | null)?.detail
  if (Array.isArray(detail)) {
    const fields: Record<string, string> = {}
    for (const item of detail as ValidationItem[]) {
      const loc = item.loc ?? []
      const key = String(loc[loc.length - 1] ?? 'request')
      if (!(key in fields)) fields[key] = item.msg ?? 'Invalid value'
    }
    const first = Object.entries(fields)[0]
    const message = first ? `Please check the input (${first[0]}: ${first[1]}).` : 'Please check the input.'
    return new ApiError(status, 'invalid_input', message, fields)
  }
  if (detail && typeof detail === 'object') {
    const d = detail as { code?: string; message?: string }
    return new ApiError(status, d.code ?? 'error', d.message ?? `The backend returned an error (${status}).`)
  }
  return new ApiError(status, 'error', `The backend returned an error (${status}).`)
}

async function request<T>(path: string, init: RequestInit = {}, timeoutMs = SHORT_TIMEOUT_MS): Promise<T> {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try {
    let res: Response
    try {
      res = await fetch(BASE + path, {
        ...init,
        signal: controller.signal,
        headers: { Accept: 'application/json', ...(init.body ? { 'Content-Type': 'application/json' } : {}) },
      })
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        throw new ApiError(0, 'timeout', 'The request took too long. Please try again.')
      }
      throw new ApiError(0, 'network', 'Cannot reach the local JobShield backend. Is it running on 127.0.0.1:8000?')
    }
    if (res.status === 204) return undefined as T
    let body: unknown = null
    try {
      body = await res.json()
    } catch {
      body = null
    }
    if (!res.ok) throw toApiError(res.status, body)
    return body as T
  } finally {
    clearTimeout(timer)
  }
}

const post = (body: unknown): RequestInit => ({ method: 'POST', body: JSON.stringify(body) })

export const getHealth = () => request<Health>('/api/health')
export const analyze = (ad: AdFields) => request<AnalyzeResponse>('/api/analyze', post(ad))
export const explain = (ad: AdFields) => request<ExplainResponse>('/api/explain', post(ad), EXPLAIN_TIMEOUT_MS)
export const saveAnalysis = (ad: AdFields, explanation: Explanation | null) =>
  request<SavedRef>('/api/history', post({ ...ad, consent: true, explanation }))
export const listHistory = (limit = 20, offset = 0) =>
  request<HistoryList>(`/api/history?limit=${limit}&offset=${offset}`)
export const getHistory = (id: number) => request<HistoryRecord>(`/api/history/${id}`)
export const deleteHistory = (id: number) => request<void>(`/api/history/${id}`, { method: 'DELETE' })
export const sendFeedback = (feedback: FeedbackRequest) => request<{ id: number }>('/api/feedback', post(feedback))
export const getModelInfo = () => request<ModelInfoResponse>('/api/model-info')
