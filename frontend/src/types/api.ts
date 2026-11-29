// Types mirror the FastAPI schemas (backend/app/schemas and backend/app/ml/model_info.py).

export type Status = 'flagged_for_review' | 'not_flagged' | 'insufficient_information'

export interface AdFields {
  title?: string | null
  company_profile?: string | null
  description?: string | null
  requirements?: string | null
  benefits?: string | null
}

export interface Health {
  status: string
  ollama: 'ok' | 'error' | 'unreachable'
  model: string // "ok" or a code such as "model_missing"
}

export interface EvidenceItem {
  category: string
  label: string
  field: string
  text: string // exact span copied from the submitted field
  start: number
  end: number
}

export interface Observation {
  code: string
  note: string
}

export interface AnalysisModelInfo {
  name: string
  version: string
  trained_on: string
  limitations: string
}

export interface AnalyzeResponse {
  status: Status
  label: string
  message: string
  evidence: EvidenceItem[]
  evidence_note: string
  observations: Observation[]
  model: AnalysisModelInfo | null
  disclaimer: string
}

export interface SignalExplanation {
  id: string
  category: string
  label: string
  field: string
  evidence_text: string
  start: number
  end: number
  explanation: string
  source: 'llm' | 'template'
}

export interface ObservationExplanation {
  id: string
  code: string
  explanation: string
  source: 'template'
}

export interface Explanation {
  summary: string
  summary_source: 'llm' | 'template'
  signals: SignalExplanation[]
  observations: ObservationExplanation[]
  source: 'llm' | 'mixed' | 'template'
  llm_status: string
  llm_model: string | null
  latency_ms: number
}

export interface ExplainResponse {
  status: Status
  label: string
  message: string
  explanation: Explanation
  disclaimer: string
}

export interface SavedRef {
  id: number
  created_at: string
}

export interface HistoryItem {
  id: number
  created_at: string
  title: string
  status: Status
}

export interface HistoryList {
  total: number
  limit: number
  offset: number
  items: HistoryItem[]
}

export interface HistoryRecord {
  id: number
  created_at: string
  fields: Required<{ [K in keyof AdFields]: string | null }>
  analysis: AnalyzeResponse
  explanation: Explanation | null
}

export type Opinion = 'looks_legitimate' | 'looks_fraudulent' | 'unsure'

export interface FeedbackRequest {
  opinion: Opinion
  analysis_id?: number | null
  shown_status?: Status | null
  note?: string | null
}

export interface Metrics {
  precision: number | null
  recall: number | null
  f1: number | null
  pr_auc: number | null
  threshold?: number | null
}

export interface CandidateRow {
  id: string | null
  model: string | null
  params: string | null
  precision: string | null
  recall: string | null
  f1: string | null
  pr_auc: string | null
  fp: string | null
  fn: string | null
}

export interface ModelInfoResponse {
  available: boolean
  missing: string[]
  model: {
    name: string | null
    params: Record<string, string> | null
    trained_at: string | null
    sklearn: string | null
    seed: number | null
    input_fields: string[] | null
    threshold_rule: string | null
  } | null
  validation_metrics_selected: Metrics | null
  test_metrics: Metrics | null
  test_confusion_matrix: { tp: number; fp: number; fn: number; tn: number } | null
  majority_baseline_test: Metrics | null
  validation_candidates: CandidateRow[] | null
  data: {
    rows_loaded: number | null
    exact_duplicate_texts_removed: number | null
    rows_after_dedup: number | null
    class_counts_original: { real: number; fraudulent: number } | null
    fraud_share_original: number | null
    splits: { split: string; rows: number; fraudulent: number; fraud_share: number; groups: number }[] | null
    leakage_checks: string | null
  } | null
  limitations: string[]
}
