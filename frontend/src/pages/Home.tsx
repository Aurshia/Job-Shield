import { Link, useOutletContext } from 'react-router-dom'
import { ServiceStatus } from '../components/ServiceStatus'
import type { HealthHandle } from '../hooks/useHealth'
import { useTitle } from '../hooks/useTitle'

export function Home() {
  useTitle('Home')
  const health = useOutletContext<HealthHandle>()
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Screen a job advertisement</h1>
      <p className="max-w-3xl text-lg">
        Paste an English job advertisement. A classifier trained on past job ads can mark it as{' '}
        <strong>Flagged for review</strong>, <strong>Not flagged</strong> or <strong>Insufficient information</strong>, and
        phrases that deserve a closer look are highlighted from your own text.
      </p>
      <div className="grid gap-4 md:grid-cols-2">
        <section className="rounded-lg border border-slate-300 bg-white p-4">
          <h2 className="text-lg font-semibold">What it can do</h2>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            <li>Compare the ad&apos;s wording with ads labelled fraudulent in an older research dataset.</li>
            <li>Highlight exact phrases such as fee requests or urgent wording.</li>
            <li>Write a short, cautious explanation using a local language model.</li>
          </ul>
        </section>
        <section className="rounded-lg border border-slate-300 bg-white p-4">
          <h2 className="text-lg font-semibold">What it cannot do</h2>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            <li>Verify an employer, a company registration or whether a job exists.</li>
            <li>Prove that an ad is, or is not, fraudulent.</li>
            <li>Promise accuracy on current job ads: the training data is from about 2012-2014.</li>
          </ul>
        </section>
      </div>
      <Link
        to="/analyse"
        className="inline-block rounded bg-slate-900 px-5 py-2.5 font-semibold text-white hover:bg-slate-700"
      >
        Start an analysis
      </Link>
      <ServiceStatus handle={health} />
    </div>
  )
}
