import type { HealthHandle } from '../hooks/useHealth'

interface Row {
  name: string
  ok: boolean
  text: string
}

function rows(handle: HealthHandle): Row[] | null {
  const { state } = handle
  if (state.kind === 'loading') return null
  if (state.kind === 'down') {
    return [{ name: 'Backend', ok: false, text: 'not reachable' }]
  }
  const { health } = state
  return [
    { name: 'Backend', ok: health.status === 'ok', text: health.status === 'ok' ? 'running' : health.status },
    { name: 'Classifier', ok: health.model === 'ok', text: health.model === 'ok' ? 'ready' : `problem (${health.model})` },
    {
      name: 'Ollama (explanations)',
      ok: health.ollama === 'ok',
      text: health.ollama === 'ok' ? 'running' : 'not running',
    },
  ]
}

export function ServiceStatus({ handle, compact = false }: { handle: HealthHandle; compact?: boolean }) {
  const list = rows(handle)
  const down = handle.state.kind === 'down'

  if (compact) {
    const allOk = list?.every((r) => r.ok) ?? false
    const label = list === null ? 'Checking local services...' : allOk ? 'Local services ready' : 'Local services need attention'
    return (
      <span
        className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-sm ${
          list === null ? 'bg-slate-100 text-slate-700' : allOk ? 'bg-green-100 text-green-900' : 'bg-amber-100 text-amber-900'
        }`}
        role="status"
      >
        <span aria-hidden="true">{list === null ? '...' : allOk ? '\u2713' : '!'}</span>
        {label}
      </span>
    )
  }

  return (
    <section aria-labelledby="status-heading" className="rounded-lg border border-slate-300 bg-white p-4">
      <div className="flex items-center justify-between gap-4">
        <h2 id="status-heading" className="text-lg font-semibold">
          Local service status
        </h2>
        <button
          type="button"
          onClick={handle.refresh}
          className="rounded border border-slate-400 px-3 py-1 text-sm hover:bg-slate-100"
        >
          Refresh
        </button>
      </div>
      {list === null ? (
        <p className="mt-3 text-slate-700">Checking...</p>
      ) : (
        <ul className="mt-3 space-y-1">
          {list.map((r) => (
            <li key={r.name}>
              <span aria-hidden="true">{r.ok ? '\u2713' : '\u2717'}</span> <strong>{r.name}:</strong> {r.text}
            </li>
          ))}
        </ul>
      )}
      {down && handle.state.kind === 'down' && (
        <p className="mt-3 text-amber-900">
          {handle.state.message} Start it in a terminal: <code>cd backend</code> then{' '}
          <code>uvicorn app.main:app --host 127.0.0.1 --port 8000</code>.
        </p>
      )}
      {handle.state.kind === 'ready' && handle.state.health.ollama !== 'ok' && (
        <p className="mt-3 text-slate-700">
          Analysis still works without Ollama. Explanations will use the built-in fallback text.
        </p>
      )}
    </section>
  )
}
