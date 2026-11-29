import type { AdFields } from '../types/api'

export const FIELD_KEYS = ['title', 'company_profile', 'description', 'requirements', 'benefits'] as const
export type FieldKey = (typeof FIELD_KEYS)[number]
export type FormValues = Record<FieldKey, string>

export const FIELD_LABELS: Record<FieldKey, string> = {
  title: 'Job title',
  company_profile: 'Company profile',
  description: 'Job description',
  requirements: 'Requirements',
  benefits: 'Benefits',
}

// Same limits as the backend (backend/app/schemas/analyze.py).
export const LIMITS: Record<FieldKey, number> = {
  title: 300,
  company_profile: 5_000,
  description: 20_000,
  requirements: 10_000,
  benefits: 5_000,
}
export const TOTAL_LIMIT = 40_000

export const EMPTY_FORM: FormValues = { title: '', company_profile: '', description: '', requirements: '', benefits: '' }

// The backend counts characters (code points), not UTF-16 units, so we do the same.
export const cpLength = (s: string): number => Array.from(s).length

export function validateForm(values: FormValues): Record<string, string> {
  const errors: Record<string, string> = {}
  let total = 0
  let anyText = false
  for (const key of FIELD_KEYS) {
    const length = cpLength(values[key])
    total += length
    if (values[key].trim() !== '') anyText = true
    if (length > LIMITS[key]) {
      errors[key] = `Too long: ${length} of ${LIMITS[key]} characters allowed.`
    }
  }
  if (!anyText) {
    errors.form = 'Enter some text first. The job description is the most useful field.'
  } else if (total > TOTAL_LIMIT) {
    errors.form = `The total text is too long (${total} of ${TOTAL_LIMIT} characters allowed).`
  }
  return errors
}

/** Only non-empty fields are sent, exactly as typed, so evidence offsets match the text on screen. */
export function toAd(values: FormValues): AdFields {
  const ad: AdFields = {}
  for (const key of FIELD_KEYS) {
    if (values[key].trim() !== '') ad[key] = values[key]
  }
  return ad
}

export const EXAMPLE_AD: FormValues = {
  title: 'Data Entry Clerk URGENT!!!',
  company_profile: '',
  description:
    'No experience needed. Earn $500 per day from home. Pay a registration fee of $50 via Western Union to start. ' +
    'Contact us on WhatsApp or jobs.apply@example.com today. Limited positions, apply now!',
  requirements: '',
  benefits: '',
}
