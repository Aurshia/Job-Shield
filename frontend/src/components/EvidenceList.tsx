import { FIELD_LABELS } from '../lib/fields'
import type { FieldKey } from '../lib/fields'
import type { AnalyzeResponse } from '../types/api'

export function EvidenceList({ analysis }: { analysis: AnalyzeResponse }) {
  const { evidence, observations } = analysis
  return (
    <section aria-labelledby="evidence-heading" className="rounded-lg border border-slate-300 bg-white p-4">
      <h2 id="evidence-heading" className="text-lg font-semibold">
        Phrases and observations
      </h2>
      <p className="mt-1 text-sm text-slate-700">{analysis.evidence_note}</p>
      <h3 className="mt-3 font-semibold">Exact phrases found in your text</h3>
      {evidence.length === 0 ? (
        <p className="mt-1">No phrases matched the fixed rules.</p>
      ) : (
        <ul className="mt-1 space-y-1">
          {evidence.map((e, i) => (
            <li key={`${e.field}-${e.start}-${i}`}>
              <q>{e.text}</q> &mdash; {e.label}{' '}
              <span className="text-sm text-slate-600">({FIELD_LABELS[e.field as FieldKey] ?? e.field})</span>
            </li>
          ))}
        </ul>
      )}
      <h3 className="mt-3 font-semibold">Other observations</h3>
      {observations.length === 0 ? (
        <p className="mt-1">None.</p>
      ) : (
        <ul className="mt-1 list-disc space-y-1 pl-5">
          {observations.map((o) => (
            <li key={o.code}>{o.note}</li>
          ))}
        </ul>
      )}
    </section>
  )
}
