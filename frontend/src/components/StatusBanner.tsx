import type { AnalyzeResponse, Status } from '../types/api'

const STYLE: Record<Status, { box: string; icon: string }> = {
  flagged_for_review: { box: 'border-amber-500 bg-amber-50 text-amber-950', icon: '\u26A0' },
  not_flagged: { box: 'border-slate-400 bg-slate-100 text-slate-900', icon: '\u25CB' },
  insufficient_information: { box: 'border-slate-400 bg-white text-slate-900', icon: '?' },
}

export function StatusBanner({ analysis }: { analysis: AnalyzeResponse }) {
  const style = STYLE[analysis.status]
  return (
    <section aria-labelledby="result-status" className={`rounded-lg border-2 p-4 ${style.box}`}>
      <h2 id="result-status" className="text-2xl font-bold">
        <span aria-hidden="true">{style.icon}</span> {analysis.label}
      </h2>
      <p className="mt-2">{analysis.message}</p>
      {analysis.status === 'not_flagged' && (
        <p className="mt-2 font-semibold">Not flagged does not mean safe. Always check an employer independently.</p>
      )}
      <p className="mt-2 text-sm">{analysis.disclaimer}</p>
    </section>
  )
}
