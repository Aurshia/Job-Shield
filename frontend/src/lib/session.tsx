import { createContext, useCallback, useContext, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import type { AdFields, AnalyzeResponse, Explanation, SavedRef } from '../types/api'
import { EMPTY_FORM } from './fields'
import type { FormValues } from './fields'

export interface AnalysisResult {
  ad: AdFields
  analysis: AnalyzeResponse
}

export interface SavedState {
  ref: SavedRef
  withExplanation: boolean
}

// Held in memory only: nothing is stored until the user explicitly saves.
interface Session {
  form: FormValues
  setForm: (values: FormValues) => void
  result: AnalysisResult | null
  setResult: (result: AnalysisResult) => void
  explanation: Explanation | null
  setExplanation: (explanation: Explanation | null) => void
  saved: SavedState | null
  setSaved: (saved: SavedState | null) => void
  reset: () => void
}

const SessionContext = createContext<Session | null>(null)

export function SessionProvider({ children }: { children: ReactNode }) {
  const [form, setForm] = useState<FormValues>(EMPTY_FORM)
  const [result, setResultState] = useState<AnalysisResult | null>(null)
  const [explanation, setExplanation] = useState<Explanation | null>(null)
  const [saved, setSaved] = useState<SavedState | null>(null)

  const setResult = useCallback((next: AnalysisResult) => {
    setResultState(next)
    setExplanation(null)
    setSaved(null)
  }, [])

  const reset = useCallback(() => {
    setForm(EMPTY_FORM)
    setResultState(null)
    setExplanation(null)
    setSaved(null)
  }, [])

  const value = useMemo(
    () => ({ form, setForm, result, setResult, explanation, setExplanation, saved, setSaved, reset }),
    [form, result, setResult, explanation, saved, reset],
  )
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>
}

export function useSession(): Session {
  const ctx = useContext(SessionContext)
  if (!ctx) throw new Error('useSession must be used inside SessionProvider')
  return ctx
}
