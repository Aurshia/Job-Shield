import { Link } from 'react-router-dom'
import { useTitle } from '../hooks/useTitle'

export function NotFound() {
  useTitle('Page not found')
  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-bold">Page not found</h1>
      <p>
        That page does not exist. <Link to="/" className="underline">Go to the home page</Link>.
      </p>
    </div>
  )
}
