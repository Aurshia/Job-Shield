import { PendingNotice } from '../components/PendingNotice'
import { useTitle } from '../hooks/useTitle'

export function ModelEvaluation() {
  useTitle('Model evaluation')
  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-bold">Model evaluation</h1>
      <PendingNotice milestone="5.5 (real held-out metrics)" />
    </div>
  )
}
