import { highlightSegments } from '../lib/highlight'
import { FIELD_KEYS, FIELD_LABELS } from '../lib/fields'
import type { AdFields, EvidenceItem } from '../types/api'

/** The submitted ad as plain text, with evidence phrases marked. Nothing is ever rendered as HTML. */
export function SubmittedText({ ad, evidence }: { ad: AdFields; evidence: EvidenceItem[] }) {
  return (
    <section aria-labelledby="submitted-heading" className="rounded-lg border border-slate-300 bg-white p-4">
      <h2 id="submitted-heading" className="text-lg font-semibold">
        Your advertisement
      </h2>
      <div className="mt-2 space-y-4">
        {FIELD_KEYS.filter((key) => ad[key]).map((key) => {
          const text = ad[key] ?? ''
          const items = evidence.filter((e) => e.field === key)
          const segments = highlightSegments(text, items)
          return (
            <div key={key}>
              <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-600">{FIELD_LABELS[key]}</h3>
              <p className="max-h-96 overflow-auto whitespace-pre-wrap break-words">
                {segments.map((seg, i) =>
                  seg.itemIndex === null ? (
                    <span key={i}>{seg.text}</span>
                  ) : (
                    <span key={i}>
                      <mark className="rounded bg-yellow-200 px-0.5 underline decoration-2 underline-offset-2">{seg.text}</mark>
                      <span className="sr-only"> (highlighted: {items[seg.itemIndex].label})</span>
                    </span>
                  ),
                )}
              </p>
            </div>
          )
        })}
      </div>
    </section>
  )
}
