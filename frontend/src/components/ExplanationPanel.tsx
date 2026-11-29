import { useEffect, useRef, useState } from 'react'
import { useElapsed } from '../hooks/useElapsed'
import { llmStatusInfo } from '../lib/llmStatus'
import { ApiError, explain } from '../services/api'
import type { AdFields, Explanation } from '../types/api'

interface Props {
  ad: AdFields
  explanation: Explanation | null
  onExplanation: (explanation: Explanation) => void
}

function friendlyError(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.code === 'model_missing' || err.code === 'model_incompatible') {
      return 'The classifier file is missing or unusable, so no explanation could be made. The earlier result above is unchanged.'
    }
    return err.message
  }
  return 'Something went wrong while generating the explanation.'
}

export function ExplanationPanel({ ad, explanation, onExplanation }: Props) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const elapsed = useElapsed(busy)
  const mounted = useRef(true)

  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])

  async function generate() {
    setBusy(true)
    setError(null)
    try {
      const response = await explain(ad)
      if (mounted.current) onExplanation(response.explanation)
    } catch (err) {
      if (mounted.current) setError(friendlyError(err))
    } finally {
      if (mounted.current) setBusy(false)
    }
  }

  const info = explanation ? llmStatusInfo(explanation.llm_status) : null
  const label = explanation ? 'Generate again' : 'Generate explanation'

  return (
    <section aria-labelledby="explain-heading" className="rounded-lg border border-slate-300 bg-white p-4">
      <h2 id="explain-heading" className="text-lg font-semibold">
        Explanation
      </h2>
      <p className="mt-1 text-sm text-slate-700">
        A short explanation of the highlighted phrases, written by the local model (qwen2.5:3b-instruct) when possible. Every
        sentence is checked against your text. It does not say whether the ad is genuine or fraudulent.
      </p>
      <div className="mt-3">
        <button
          type="button"
          onClick={generate}
          disabled={busy}
          className="rounded bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-slate-700 disabled:opacity-60"
        >
          {busy ? 'Generating...' : label}
        </button>
      </div>
      {busy && (
        <p role="status" className="mt-3 text-slate-800">
          Generating with the local model ({elapsed}s). On this laptop it can take a minute, longer the first time. You can keep
          reading the result above.
        </p>
      )}
      {error && (
        <div role="alert" className="mt-3 rounded border border-red-400 bg-red-50 p-3 text-red-900">
          <p>{error}</p>
          <button type="button" onClick={generate} disabled={busy} className="mt-2 rounded border border-red-700 px-3 py-1">
            Try again
          </button>
        </div>
      )}
      {explanation && info && !busy && (
        <div className="mt-4 space-y-3">
          <p>
            <strong>Summary: </strong>
            {explanation.summary}{' '}
            <span className="rounded bg-slate-200 px-1.5 text-xs">
              {explanation.summary_source === 'llm' ? 'Local model' : 'Standard text'}
            </span>
          </p>
          {explanation.signals.length > 0 && (
            <ul className="space-y-2">
              {explanation.signals.map((s) => (
                <li key={s.id}>
                  <q>{s.evidence_text}</q>: {s.explanation}{' '}
                  <span className="rounded bg-slate-200 px-1.5 text-xs">{s.source === 'llm' ? 'Local model' : 'Standard text'}</span>
                </li>
              ))}
            </ul>
          )}
          {explanation.observations.length > 0 && (
            <ul className="list-disc space-y-1 pl-5">
              {explanation.observations.map((o) => (
                <li key={o.id}>{o.explanation}</li>
              ))}
            </ul>
          )}
          <p className="text-sm text-slate-700" role="status">
            {info.text} (took {(explanation.latency_ms / 1000).toFixed(1)}s)
          </p>
          {info.retry && (
            <button type="button" onClick={generate} disabled={busy} className="rounded border border-slate-500 px-3 py-1.5 hover:bg-slate-100">
              Try the local model again
            </button>
          )}
        </div>
      )}
    </section>
  )
}
