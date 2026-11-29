import { useEffect, useRef } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { EvidenceList } from '../components/EvidenceList'
import { ExplanationPanel } from '../components/ExplanationPanel'
import { ModelDetails } from '../components/ModelDetails'
import { SaveControls } from '../components/SaveControls'
import { StatusBanner } from '../components/StatusBanner'
import { SubmittedText } from '../components/SubmittedText'
import { useTitle } from '../hooks/useTitle'
import { useSession } from '../lib/session'

export function Results() {
  useTitle('Result')
  const navigate = useNavigate()
  const session = useSession()
  const heading = useRef<HTMLHeadingElement>(null)
  const { result } = session

  useEffect(() => {
    heading.current?.focus()
  }, [])

  if (!result) {
    return (
      <div className="space-y-4">
        <h1 className="text-3xl font-bold">Result</h1>
        <p>There is no analysis to show yet.</p>
        <Link to="/analyse" className="inline-block rounded bg-slate-900 px-5 py-2.5 font-semibold text-white">
          Analyse a job ad
        </Link>
      </div>
    )
  }

  return (
    <div className="space-y-5">
      <h1 ref={heading} tabIndex={-1} className="text-3xl font-bold focus:outline-none">
        Result
      </h1>
      <StatusBanner analysis={result.analysis} />
      <SubmittedText ad={result.ad} evidence={result.analysis.evidence} />
      <EvidenceList analysis={result.analysis} />
      <ExplanationPanel ad={result.ad} explanation={session.explanation} onExplanation={session.setExplanation} />
      <SaveControls ad={result.ad} explanation={session.explanation} saved={session.saved} onSaved={session.setSaved} />
      <ModelDetails analysis={result.analysis} />
      <div className="flex flex-wrap gap-3">
        <Link to="/analyse" className="rounded border border-slate-500 px-4 py-2 hover:bg-slate-100">
          Edit this ad
        </Link>
        <button
          type="button"
          onClick={() => {
            session.reset()
            navigate('/analyse')
          }}
          className="rounded border border-slate-500 px-4 py-2 hover:bg-slate-100"
        >
          Start a new analysis
        </button>
      </div>
    </div>
  )
}
