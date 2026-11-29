import { useCallback, useEffect, useState } from 'react'
import { ApiError, getHealth } from '../services/api'
import type { Health } from '../types/api'

export type HealthState =
  | { kind: 'loading' }
  | { kind: 'ready'; health: Health }
  | { kind: 'down'; message: string }

export interface HealthHandle {
  state: HealthState
  refresh: () => void
}

const POLL_MS = 30_000

export function useHealth(): HealthHandle {
  const [state, setState] = useState<HealthState>({ kind: 'loading' })

  const refresh = useCallback(() => {
    getHealth()
      .then((health) => setState({ kind: 'ready', health }))
      .catch((err: unknown) =>
        setState({ kind: 'down', message: err instanceof ApiError ? err.message : 'Backend not reachable.' }),
      )
  }, [])

  useEffect(() => {
    refresh()
    const timer = setInterval(refresh, POLL_MS)
    return () => clearInterval(timer)
  }, [refresh])

  return { state, refresh }
}
