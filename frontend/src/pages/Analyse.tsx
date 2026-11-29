import { PendingNotice } from '../components/PendingNotice'
import { useTitle } from '../hooks/useTitle'

export function Analyse() {
  useTitle('Analyse')
  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-bold">Analyse a job ad</h1>
      <PendingNotice milestone="5.3 (form and results)" />
    </div>
  )
}
