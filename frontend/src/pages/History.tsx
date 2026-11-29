import { PendingNotice } from '../components/PendingNotice'
import { useTitle } from '../hooks/useTitle'

export function History() {
  useTitle('History')
  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-bold">Saved analyses</h1>
      <PendingNotice milestone="5.4 (history and feedback)" />
    </div>
  )
}
