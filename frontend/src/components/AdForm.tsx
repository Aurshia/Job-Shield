import type { FormEvent } from 'react'
import { cpLength, FIELD_KEYS, FIELD_LABELS, LIMITS } from '../lib/fields'
import type { FieldKey, FormValues } from '../lib/fields'

interface Props {
  values: FormValues
  errors: Record<string, string>
  busy: boolean
  onChange: (key: FieldKey, value: string) => void
  onSubmit: () => void
  onClear: () => void
  onExample: () => void
}

const ROWS: Record<FieldKey, number> = { title: 1, company_profile: 3, description: 10, requirements: 4, benefits: 3 }
const REQUIRED_NOTE: Record<FieldKey, string> = {
  title: 'optional',
  company_profile: 'optional',
  description: 'main field',
  requirements: 'optional',
  benefits: 'optional',
}

export function AdForm({ values, errors, busy, onChange, onSubmit, onClear, onExample }: Props) {
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (!busy) onSubmit()
  }
  return (
    <form onSubmit={submit} noValidate className="space-y-5" aria-busy={busy}>
      {errors.form && (
        <p role="alert" className="rounded border border-red-400 bg-red-50 p-3 text-red-900">
          {errors.form}
        </p>
      )}
      {FIELD_KEYS.map((key) => {
        const length = cpLength(values[key])
        const error = errors[key]
        const id = `field-${key}`
        return (
          <div key={key}>
            <label htmlFor={id} className="block font-semibold">
              {FIELD_LABELS[key]} <span className="font-normal text-slate-600">({REQUIRED_NOTE[key]})</span>
            </label>
            <textarea
              id={id}
              name={key}
              rows={ROWS[key]}
              value={values[key]}
              onChange={(e) => onChange(key, e.target.value)}
              aria-invalid={error ? true : undefined}
              aria-describedby={`${id}-count${error ? ` ${id}-error` : ''}`}
              disabled={busy}
              className={`mt-1 w-full rounded border p-2 font-sans ${error ? 'border-red-600' : 'border-slate-400'}`}
            />
            <div className="flex justify-between text-sm">
              <span id={`${id}-error`} role={error ? 'alert' : undefined} className="text-red-800">
                {error}
              </span>
              <span id={`${id}-count`} className={length > LIMITS[key] ? 'text-red-800' : 'text-slate-600'}>
                {length} / {LIMITS[key]}
              </span>
            </div>
          </div>
        )
      })}
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="submit"
          disabled={busy}
          className="rounded bg-slate-900 px-5 py-2.5 font-semibold text-white hover:bg-slate-700 disabled:opacity-60"
        >
          {busy ? 'Analysing...' : 'Analyse Job'}
        </button>
        <button type="button" onClick={onClear} disabled={busy} className="rounded border border-slate-500 px-4 py-2.5 hover:bg-slate-100">
          Clear
        </button>
        <button type="button" onClick={onExample} disabled={busy} className="rounded border border-slate-500 px-4 py-2.5 hover:bg-slate-100">
          Insert an illustrative example
        </button>
      </div>
      {busy && (
        <p role="status" className="text-slate-700">
          Analysing on this computer. This usually takes a moment.
        </p>
      )}
    </form>
  )
}
