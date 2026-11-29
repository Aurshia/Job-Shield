import type { AnalyzeResponse } from '../types/api'

export function ModelDetails({ analysis }: { analysis: AnalyzeResponse }) {
  const model = analysis.model
  return (
    <details className="rounded-lg border border-slate-300 bg-white p-4">
      <summary className="cursor-pointer font-semibold">About this result (model details)</summary>
      {model ? (
        <dl className="mt-3 space-y-1 text-sm">
          <div><dt className="inline font-semibold">Model: </dt><dd className="inline">{model.name}</dd></div>
          <div><dt className="inline font-semibold">Version: </dt><dd className="inline">{model.version}</dd></div>
          <div><dt className="inline font-semibold">Trained on: </dt><dd className="inline">{model.trained_on}</dd></div>
          <div><dt className="inline font-semibold">Limits: </dt><dd className="inline">{model.limitations}</dd></div>
        </dl>
      ) : (
        <p className="mt-3 text-sm">No model was used because there was not enough text.</p>
      )}
    </details>
  )
}
