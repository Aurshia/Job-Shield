import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import type { AnalyzeResponse, Explanation } from './types/api'

const DESCRIPTION = 'No experience needed. Pay a registration fee of $50 via Western Union to start. Apply now!'

function analysis(overrides: Partial<AnalyzeResponse> = {}): AnalyzeResponse {
  return {
    status: 'flagged_for_review',
    label: 'Flagged for review',
    message: 'The model found this ad similar to fraudulent ads in its training data. This is not a verdict that the ad is fraudulent.',
    evidence: [
      { category: 'low_barrier_claim', label: 'Says no experience or skills are needed', field: 'description', text: 'No experience needed', start: 0, end: 20 },
      { category: 'payment_request', label: 'Mentions a fee, deposit or money transfer', field: 'description', text: 'registration fee', start: 28, end: 44 },
    ],
    evidence_note: 'Highlighted phrases are shown for your attention only.',
    observations: [{ code: 'missing_company_profile', note: 'No company profile text was provided.' }],
    model: { name: 'svm on TF-IDF text features', version: '2026-11-27-abc', trained_on: 'EMSCAD job ads (English, about 2012-2014)', limitations: 'Flags ads for review; not proof of fraud.' },
    disclaimer: 'This is an automated screening aid.',
    ...overrides,
  }
}

function explanation(llm_status = 'ok', source: 'llm' | 'template' = 'llm'): Explanation {
  return {
    summary: 'Two highlighted phrases are worth a closer look.',
    summary_source: source,
    signals: [{ id: 'E1', category: 'payment_request', label: 'x', field: 'description', evidence_text: 'registration fee', start: 28, end: 44, explanation: 'Mentions a payment before work starts.', source }],
    observations: [{ id: 'O1', code: 'missing_company_profile', explanation: 'No company profile text was provided.', source: 'template' }],
    source,
    llm_status,
    llm_model: 'qwen2.5:3b-instruct',
    latency_ms: 21300,
  }
}

type Handler = (body: Record<string, unknown>, init?: RequestInit) => Response | Promise<Response>
let calls: { url: string; method: string; body: Record<string, unknown> | null }[]

function json(status: number, body: unknown) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

function mockApi(routes: Record<string, Handler>) {
  calls = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init?: RequestInit) => {
      const path = url.replace('http://127.0.0.1:8000', '')
      const method = init?.method ?? 'GET'
      const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : null
      calls.push({ url: path, method, body })
      if (path === '/api/health') return json(200, { status: 'ok', ollama: 'ok', model: 'ok' })
      const handler = routes[`${method} ${path.split('?')[0]}`]
      if (!handler) return json(404, { detail: { code: 'not_found', message: 'no route in test' } })
      return handler(body ?? {}, init)
    }),
  )
}

function open(path: string) {
  window.history.pushState({}, '', path)
  return render(<App />)
}

function typeDescription(text: string) {
  fireEvent.change(screen.getByLabelText(/job description/i), { target: { value: text } })
}

const submit = () => fireEvent.click(screen.getByRole('button', { name: 'Analyse Job' }))

async function reachResults(extra: Record<string, Handler> = {}) {
  mockApi({ 'POST /api/analyze': () => json(200, analysis()), ...extra })
  open('/analyse')
  typeDescription(DESCRIPTION)
  submit()
  await screen.findByRole('heading', { name: 'Flagged for review' })
}

beforeEach(() => window.history.pushState({}, '', '/'))
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('Analyse form', () => {
  it('labels fields, marks optional ones and counts characters', () => {
    mockApi({})
    open('/analyse')
    expect(screen.getByLabelText(/job title/i)).toBeTruthy()
    expect(screen.getAllByText(/\(optional\)/i).length).toBeGreaterThanOrEqual(4)
    expect(screen.getByText(/\(main field\)/i)).toBeTruthy()
    typeDescription('hello')
    expect(screen.getByText('5 / 20000')).toBeTruthy()
  })

  it('does not call the backend when the form is empty and shows a clear error', () => {
    mockApi({ 'POST /api/analyze': () => json(200, analysis()) })
    open('/analyse')
    submit()
    expect(screen.getByRole('alert').textContent).toMatch(/enter some text/i)
    expect(calls.some((c) => c.url === '/api/analyze')).toBe(false)
  })

  it('shows a per-field error for text that is too long', () => {
    mockApi({})
    open('/analyse')
    fireEvent.change(screen.getByLabelText(/job title/i), { target: { value: 'x'.repeat(301) } })
    typeDescription('some text')
    submit()
    expect(screen.getByText(/too long: 301 of 300/i)).toBeTruthy()
    expect(screen.getByLabelText(/job title/i).getAttribute('aria-invalid')).toBe('true')
  })

  it('shows a loading state, then the result, and sends only the filled fields', async () => {
    let release: (r: Response) => void = () => {}
    mockApi({ 'POST /api/analyze': () => new Promise<Response>((resolve) => (release = resolve)) })
    open('/analyse')
    typeDescription(DESCRIPTION)
    submit()
    const busy = await screen.findByRole('button', { name: 'Analysing...' })
    expect((busy as HTMLButtonElement).disabled).toBe(true)
    release(json(200, analysis()))
    await screen.findByRole('heading', { name: 'Flagged for review' })
    expect(calls.find((c) => c.url === '/api/analyze')?.body).toEqual({ description: DESCRIPTION })
  })

  it('explains a backend that is not running', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new TypeError('Failed to fetch'))))
    open('/analyse')
    typeDescription(DESCRIPTION)
    submit()
    expect((await screen.findByRole('alert')).textContent).toMatch(/cannot reach the local jobshield backend/i)
    expect(screen.getByRole('button', { name: 'Analyse Job' })).toBeTruthy() // can retry
  })

  it('explains a missing classifier (503)', async () => {
    mockApi({ 'POST /api/analyze': () => json(503, { detail: { code: 'model_missing', message: 'x' } }) })
    open('/analyse')
    typeDescription(DESCRIPTION)
    submit()
    expect((await screen.findByRole('alert')).textContent).toMatch(/train_models\.py/)
  })

  it('maps backend 422 messages onto fields', async () => {
    mockApi({ 'POST /api/analyze': () => json(422, { detail: [{ loc: ['body', 'description'], msg: 'String should have at most 20000 characters' }] }) })
    open('/analyse')
    typeDescription(DESCRIPTION)
    submit()
    expect(await screen.findByText(/at most 20000/i)).toBeTruthy()
  })

  it('inserts an example that is labelled illustrative, and Clear empties the form', () => {
    mockApi({})
    open('/analyse')
    fireEvent.click(screen.getByRole('button', { name: /illustrative example/i }))
    expect(screen.getByText(/made up and is not a real job advertisement/i)).toBeTruthy()
    expect((screen.getByLabelText(/job description/i) as HTMLTextAreaElement).value).toMatch(/registration fee/)
    fireEvent.click(screen.getByRole('button', { name: 'Clear' }))
    expect((screen.getByLabelText(/job description/i) as HTMLTextAreaElement).value).toBe('')
  })
})

describe('Results', () => {
  it('shows the qualified status, exact highlights, evidence and model details', async () => {
    await reachResults()
    expect(screen.getByText(/is not a verdict that the ad is fraudulent/i)).toBeTruthy()
    const marks = Array.from(document.querySelectorAll('mark')).map((m) => m.textContent)
    expect(marks).toEqual(['No experience needed', 'registration fee'])
    const evidence = screen.getByRole('heading', { name: 'Phrases and observations' }).closest('section') as HTMLElement
    expect(within(evidence).getByText(/no company profile text was provided/i)).toBeTruthy()
    expect(screen.getByText(/about this result/i)).toBeTruthy()
  })

  it('says "not flagged does not mean safe"', async () => {
    mockApi({ 'POST /api/analyze': () => json(200, analysis({ status: 'not_flagged', label: 'Not flagged', evidence: [], observations: [] })) })
    open('/analyse')
    typeDescription('We are hiring a developer to build internal tools.')
    submit()
    await screen.findByRole('heading', { name: 'Not flagged' })
    expect(screen.getByText(/not flagged does not mean safe/i)).toBeTruthy()
    expect(document.querySelectorAll('mark')).toHaveLength(0)
  })

  it('shows insufficient information without model details', async () => {
    mockApi({ 'POST /api/analyze': () => json(200, analysis({ status: 'insufficient_information', label: 'Insufficient information', model: null, evidence: [] })) })
    open('/analyse')
    typeDescription('Pay a fee')
    submit()
    await screen.findByRole('heading', { name: 'Insufficient information' })
    fireEvent.click(screen.getByText(/about this result/i))
    expect(screen.getByText(/no model was used/i)).toBeTruthy()
  })

  it('renders pasted HTML and scripts as plain text, never as markup', async () => {
    const evil = '<img src=x onerror="alert(1)"><script>alert(2)</script> Pay a registration fee'
    mockApi({
      'POST /api/analyze': () =>
        json(200, analysis({ evidence: [{ category: 'payment_request', label: 'fee', field: 'description', text: 'registration fee', start: evil.length - 16, end: evil.length }], observations: [] })),
    })
    open('/analyse')
    typeDescription(evil)
    submit()
    await screen.findByRole('heading', { name: 'Flagged for review' })
    expect(document.querySelector('main img')).toBeNull()
    expect(document.querySelector('main script')).toBeNull()
    expect(screen.getByText(/<img src=x onerror="alert\(1\)">/)).toBeTruthy()
    expect(document.querySelector('mark')?.textContent).toBe('registration fee')
  })

  it('highlights correctly when the text contains an emoji', async () => {
    const text = '\u{1F642} Pay a registration fee'
    mockApi({
      'POST /api/analyze': () => json(200, analysis({ evidence: [{ category: 'payment_request', label: 'fee', field: 'description', text: 'registration fee', start: 8, end: 24 }], observations: [] })),
    })
    open('/analyse')
    typeDescription(text)
    submit()
    await screen.findByRole('heading', { name: 'Flagged for review' })
    expect(document.querySelector('mark')?.textContent).toBe('registration fee')
  })

  it('shows a helpful page when there is no analysis yet', () => {
    mockApi({})
    open('/results')
    expect(screen.getByText(/no analysis to show yet/i)).toBeTruthy()
    expect(screen.getByRole('link', { name: /analyse a job ad/i })).toBeTruthy()
  })
})

describe('Explanation', () => {
  it('shows loading, then sentences labelled by source', async () => {
    let release: (r: Response) => void = () => {}
    await reachResults({ 'POST /api/explain': () => new Promise<Response>((resolve) => (release = resolve)) })
    fireEvent.click(screen.getByRole('button', { name: 'Generate explanation' }))
    expect((await screen.findByText(/generating with the local model/i)).textContent).toMatch(/\(\d+s\)/)
    release(json(200, { status: 'flagged_for_review', label: 'Flagged for review', message: 'm', explanation: explanation(), disclaimer: 'd' }))
    expect(await screen.findByText(/mentions a payment before work starts/i)).toBeTruthy()
    expect(screen.getAllByText('Local model').length).toBeGreaterThan(0)
    expect(screen.getByText(/passed the checks against your text/i)).toBeTruthy()
    expect(calls.find((c) => c.url === '/api/explain')?.body).toEqual({ description: DESCRIPTION })
  })

  it('shows the fallback wording and a retry when Ollama is stopped', async () => {
    await reachResults({
      'POST /api/explain': () => json(200, { status: 'flagged_for_review', label: 'x', message: 'm', explanation: explanation('ollama_unavailable', 'template'), disclaimer: 'd' }),
    })
    fireEvent.click(screen.getByRole('button', { name: 'Generate explanation' }))
    expect(await screen.findByText(/ollama is not running, so standard wording is shown/i)).toBeTruthy()
    expect(screen.getAllByText('Standard text').length).toBeGreaterThan(0)
    expect(screen.getByRole('button', { name: /try the local model again/i })).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'Flagged for review' })).toBeTruthy() // result unchanged
  })

  it('keeps the result visible and offers retry when the explain request itself fails', async () => {
    let attempts = 0
    await reachResults({
      'POST /api/explain': () => {
        attempts += 1
        return attempts === 1
          ? json(503, { detail: { code: 'model_missing', message: 'x' } })
          : json(200, { status: 'flagged_for_review', label: 'x', message: 'm', explanation: explanation(), disclaimer: 'd' })
      },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Generate explanation' }))
    expect((await screen.findByRole('alert')).textContent).toMatch(/classifier file is missing/i)
    expect(screen.getByRole('heading', { name: 'Flagged for review' })).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText(/mentions a payment before work starts/i)).toBeTruthy()
  })
})

describe('Save', () => {
  it('needs explicit consent, sends consent true, then allows deleting the saved copy', async () => {
    await reachResults({
      'POST /api/history': () => json(201, { id: 7, created_at: '2026-11-29T00:00:00+00:00' }),
      'DELETE /api/history/7': () => new Response(null, { status: 204 }),
    })
    expect(calls.some((c) => c.url === '/api/history')).toBe(false) // nothing saved automatically
    fireEvent.click(screen.getByRole('button', { name: 'Save this analysis' }))
    const confirm = screen.getByRole('button', { name: 'Confirm save' }) as HTMLButtonElement
    expect(confirm.disabled).toBe(true)
    fireEvent.click(screen.getByRole('checkbox'))
    expect(confirm.disabled).toBe(false)
    fireEvent.click(confirm)
    expect(await screen.findByText(/saved \(record 7\)/i)).toBeTruthy()
    expect(calls.find((c) => c.url === '/api/history')?.body).toMatchObject({ description: DESCRIPTION, consent: true, explanation: null })
    fireEvent.click(screen.getByRole('button', { name: 'Delete saved copy' }))
    await waitFor(() => expect(screen.getByRole('button', { name: 'Save this analysis' })).toBeTruthy())
    expect(calls.some((c) => c.method === 'DELETE' && c.url === '/api/history/7')).toBe(true)
  })

  it('shows a clear error when saving fails and lets the user retry', async () => {
    await reachResults({ 'POST /api/history': () => json(503, { detail: { code: 'database_error', message: 'The local database could not be used.' } }) })
    fireEvent.click(screen.getByRole('button', { name: 'Save this analysis' }))
    fireEvent.click(screen.getByRole('checkbox'))
    fireEvent.click(screen.getByRole('button', { name: 'Confirm save' }))
    expect((await screen.findByRole('alert')).textContent).toMatch(/local database could not be used/i)
    expect((screen.getByRole('button', { name: 'Confirm save' }) as HTMLButtonElement).disabled).toBe(false)
  })
})
