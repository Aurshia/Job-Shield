import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AdForm } from '../components/AdForm'
import { useTitle } from '../hooks/useTitle'
import { EXAMPLE_AD, toAd, validateForm } from '../lib/fields'
import type { FieldKey } from '../lib/fields'
import { useSession } from '../lib/session'
import { analyze, ApiError } from '../services/api'

function describe(err: unknown): { form: string; fields: Record<string, string> } {
  if (err instanceof ApiError) {
    if (err.code === 'invalid_input') return { form: 'The backend rejected the input. Please fix the marked fields.', fields: err.fields }
    if (err.code === 'model_missing' || err.code === 'model_incompatible') {
      return { form: 'The classifier file is missing or unusable. Run the training script (backend/scripts/train_models.py) and restart the backend.', fields: {} }
    }
    return { form: err.message, fields: {} }
  }
  return { form: 'Something went wrong. Please try again.', fields: {} }
}

export function Analyse() {
  useTitle('Analyse')
  const navigate = useNavigate()
  const session = useSession()
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState<string | null>(null)

  const onChange = (key: FieldKey, value: string) => {
    session.setForm({ ...session.form, [key]: value })
    if (errors[key] || errors.form) setErrors({})
  }

  async function onSubmit() {
    const found = validateForm(session.form)
    setErrors(found)
    if (Object.keys(found).length > 0) return
    const ad = toAd(session.form)
    setBusy(true)
    try {
      const analysis = await analyze(ad)
      session.setResult({ ad, analysis })
      navigate('/results')
    } catch (err) {
      const info = describe(err)
      setErrors({ form: info.form, ...info.fields })
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-bold">Analyse a job ad</h1>
      <p className="max-w-3xl">
        Paste the advertisement text below. Only the fields you fill in are used. Your text is analysed on this computer and is not
        saved unless you choose to save it.
      </p>
      {note && (
        <p role="status" className="rounded border border-slate-400 bg-slate-100 p-3">
          {note}
        </p>
      )}
      <AdForm
        values={session.form}
        errors={errors}
        busy={busy}
        onChange={onChange}
        onSubmit={onSubmit}
        onClear={() => {
          session.reset()
          setErrors({})
          setNote(null)
        }}
        onExample={() => {
          session.setForm(EXAMPLE_AD)
          setErrors({})
          setNote('An illustrative example was inserted. It is made up and is not a real job advertisement.')
        }}
      />
    </div>
  )
}
