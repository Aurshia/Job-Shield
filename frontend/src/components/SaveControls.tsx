import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ApiError, deleteHistory, saveAnalysis } from '../services/api'
import type { SavedState } from '../lib/session'
import type { AdFields, Explanation } from '../types/api'

interface Props {
  ad: AdFields
  explanation: Explanation | null
  saved: SavedState | null
  onSaved: (saved: SavedState | null) => void
}

export function SaveControls({ ad, explanation, saved, onSaved }: Props) {
  const [asking, setAsking] = useState(false)
  const [consent, setConsent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function save() {
    setBusy(true)
    setError(null)
    try {
      const ref = await saveAnalysis(ad, explanation)
      onSaved({ ref, withExplanation: explanation !== null })
      setAsking(false)
      setConsent(false)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'The analysis could not be saved.')
    } finally {
      setBusy(false)
    }
  }

  async function remove() {
    if (!saved) return
    setBusy(true)
    setError(null)
    try {
      await deleteHistory(saved.ref.id)
      onSaved(null)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'The saved copy could not be deleted.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <section aria-labelledby="save-heading" className="rounded-lg border border-slate-300 bg-white p-4">
      <h2 id="save-heading" className="text-lg font-semibold">
        Save on this computer
      </h2>
      <p className="mt-1 text-sm text-slate-700">Nothing is saved unless you choose to. Saved copies stay on this computer and you can delete them.</p>
      {error && (
        <p role="alert" className="mt-3 rounded border border-red-400 bg-red-50 p-3 text-red-900">
          {error}
        </p>
      )}
      {saved ? (
        <div className="mt-3 space-y-2" role="status">
          <p>
            Saved (record {saved.ref.id}). <Link to="/history" className="underline">Open History</Link>
          </p>
          {explanation && !saved.withExplanation && (
            <p className="text-sm text-slate-700">The saved copy does not include the explanation shown above. Delete it and save again to include it.</p>
          )}
          <button type="button" onClick={remove} disabled={busy} className="rounded border border-red-700 px-3 py-1.5 text-red-900 hover:bg-red-50">
            {busy ? 'Deleting...' : 'Delete saved copy'}
          </button>
        </div>
      ) : asking ? (
        <div className="mt-3 space-y-3">
          <label className="flex items-start gap-2">
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-1" />
            <span>I agree to store this advertisement and its result in the local database on this computer.</span>
          </label>
          <div className="flex gap-3">
            <button
              type="button"
              onClick={save}
              disabled={!consent || busy}
              className="rounded bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-slate-700 disabled:opacity-50"
            >
              {busy ? 'Saving...' : 'Confirm save'}
            </button>
            <button type="button" onClick={() => setAsking(false)} disabled={busy} className="rounded border border-slate-500 px-4 py-2">
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <button type="button" onClick={() => setAsking(true)} className="mt-3 rounded border border-slate-500 px-4 py-2 hover:bg-slate-100">
          Save this analysis
        </button>
      )}
    </section>
  )
}
