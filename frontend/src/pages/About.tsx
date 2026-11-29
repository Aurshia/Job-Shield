import { PendingNotice } from '../components/PendingNotice'
import { useTitle } from '../hooks/useTitle'

export function About() {
  useTitle('About')
  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-bold">About JobShield</h1>
      <PendingNotice milestone="5.5 (about and privacy)" />
    </div>
  )
}
