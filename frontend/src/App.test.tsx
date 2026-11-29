import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from './App'

function mockBackend(health: unknown | Error) {
  vi.stubGlobal(
    'fetch',
    vi.fn(() =>
      health instanceof Error
        ? Promise.reject(health)
        : Promise.resolve(new Response(JSON.stringify(health), { status: 200, headers: { 'Content-Type': 'application/json' } })),
    ),
  )
}

function open(path: string) {
  window.history.pushState({}, '', path)
  return render(<App />)
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('app shell', () => {
  it('shows the home page, navigation, skip link and ready status', async () => {
    mockBackend({ status: 'ok', ollama: 'ok', model: 'ok' })
    open('/')
    expect(screen.getByRole('heading', { level: 1, name: /screen a job advertisement/i })).toBeTruthy()
    expect(screen.getByRole('navigation', { name: 'Main' })).toBeTruthy()
    expect(screen.getByText(/skip to main content/i)).toBeTruthy()
    for (const name of ['Home', 'Analyse', 'History', 'Model evaluation', 'About']) {
      expect(screen.getByRole('link', { name })).toBeTruthy()
    }
    await waitFor(() => expect(screen.getAllByText(/local services ready/i).length).toBeGreaterThan(0))
    expect(screen.getByText('Classifier:').parentElement?.textContent).toContain('ready')
  })

  it('says analysis still works when only Ollama is stopped', async () => {
    mockBackend({ status: 'ok', ollama: 'unreachable', model: 'ok' })
    open('/')
    await waitFor(() => expect(screen.getByText(/analysis still works without ollama/i)).toBeTruthy())
    expect(screen.getByText(/local services need attention/i)).toBeTruthy()
  })

  it('explains how to start the backend when it is not reachable', async () => {
    mockBackend(new TypeError('Failed to fetch'))
    open('/')
    await waitFor(() => expect(screen.getByText(/cannot reach the local jobshield backend/i)).toBeTruthy())
    expect(screen.getByText(/uvicorn app.main:app/)).toBeTruthy()
  })

  it('reports a classifier problem by name', async () => {
    mockBackend({ status: 'ok', ollama: 'ok', model: 'model_missing' })
    open('/')
    await waitFor(() => expect(screen.getByText(/problem \(model_missing\)/i)).toBeTruthy())
  })

  it('navigates between pages and marks the current one', async () => {
    mockBackend({ status: 'ok', ollama: 'ok', model: 'ok' })
    open('/')
    fireEvent.click(screen.getByRole('link', { name: 'History' }))
    expect(screen.getByRole('heading', { name: /saved analyses/i })).toBeTruthy()
    expect(screen.getByRole('link', { name: 'History' }).getAttribute('aria-current')).toBe('page')
    expect(screen.getByRole('note').textContent).toMatch(/not built yet/i)
  })

  it('shows a not-found page for unknown addresses', () => {
    mockBackend({ status: 'ok', ollama: 'ok', model: 'ok' })
    open('/does-not-exist')
    expect(screen.getByRole('heading', { name: /page not found/i })).toBeTruthy()
  })
})
