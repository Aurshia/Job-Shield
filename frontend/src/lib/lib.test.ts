import { describe, expect, it } from 'vitest'
import { EMPTY_FORM, LIMITS, TOTAL_LIMIT, toAd, validateForm } from './fields'
import { highlightSegments } from './highlight'
import { llmStatusInfo } from './llmStatus'

describe('validateForm', () => {
  it('needs some text', () => {
    expect(validateForm(EMPTY_FORM).form).toMatch(/enter some text/i)
    expect(validateForm({ ...EMPTY_FORM, description: '   \n ' }).form).toBeTruthy()
  })
  it('accepts a normal ad', () => {
    expect(validateForm({ ...EMPTY_FORM, description: 'We are hiring a developer.' })).toEqual({})
  })
  it('enforces the same per-field limits as the backend', () => {
    const errors = validateForm({ ...EMPTY_FORM, title: 'x'.repeat(LIMITS.title + 1), description: 'ok' })
    expect(errors.title).toMatch(/too long/i)
  })
  it('enforces the total limit', () => {
    const big = { title: 'a'.repeat(300), company_profile: 'b'.repeat(5000), description: 'c'.repeat(20000), requirements: 'd'.repeat(10000), benefits: 'e'.repeat(5000) }
    expect(300 + 5000 + 20000 + 10000 + 5000).toBeGreaterThan(TOTAL_LIMIT)
    expect(validateForm(big).form).toMatch(/total text is too long/i)
  })
  it('counts characters like the backend (an emoji is one character)', () => {
    const errors = validateForm({ ...EMPTY_FORM, title: '\u{1F600}'.repeat(300) })
    expect(errors.title).toBeUndefined()
  })
})

describe('toAd', () => {
  it('sends only non-empty fields, unchanged', () => {
    expect(toAd({ ...EMPTY_FORM, title: ' Dev ', description: 'Text\nmore', benefits: '   ' })).toEqual({ title: ' Dev ', description: 'Text\nmore' })
  })
})

describe('highlightSegments', () => {
  it('splits plain and highlighted text', () => {
    const text = 'Pay a registration fee now'
    const segs = highlightSegments(text, [{ start: 6, end: 22, text: 'registration fee' }])
    expect(segs.map((s) => s.text)).toEqual(['Pay a ', 'registration fee', ' now'])
    expect(segs.map((s) => s.itemIndex)).toEqual([null, 0, null])
  })
  it('converts code-point offsets (backend) to UTF-16 positions (browser)', () => {
    const text = '\u{1F642} Pay a fee now' // the emoji is 1 code point but 2 UTF-16 units
    const segs = highlightSegments(text, [{ start: 2, end: 10, text: 'Pay a fe' }])
    expect(segs.find((s) => s.itemIndex === 0)?.text).toBe('Pay a fe')
  })
  it('never highlights a span that does not match the text', () => {
    const segs = highlightSegments('Pay a fee', [{ start: 0, end: 3, text: 'XYZ' }, { start: 50, end: 60, text: 'nope' }])
    expect(segs).toEqual([{ text: 'Pay a fee', itemIndex: null }])
  })
  it('skips overlapping spans and keeps order', () => {
    const segs = highlightSegments('abcdef', [{ start: 2, end: 5, text: 'cde' }, { start: 0, end: 3, text: 'abc' }])
    expect(segs.map((s) => s.text).join('')).toBe('abcdef')
    expect(segs.filter((s) => s.itemIndex !== null)).toHaveLength(1)
  })
  it('returns the text unchanged as plain strings when there is no evidence', () => {
    expect(highlightSegments('<b>hi</b>', [])).toEqual([{ text: '<b>hi</b>', itemIndex: null }])
    expect(highlightSegments('', [])).toEqual([])
  })
})

describe('llmStatusInfo', () => {
  it('explains each backend code and offers retry only when it can help', () => {
    expect(llmStatusInfo('ok').retry).toBe(false)
    expect(llmStatusInfo('ollama_unavailable').retry).toBe(true)
    expect(llmStatusInfo('ollama_timeout').retry).toBe(true)
    expect(llmStatusInfo('rejected_by_validation').retry).toBe(true)
    expect(llmStatusInfo('ollama_model_missing').retry).toBe(false)
    expect(llmStatusInfo('something_new').text).toBeTruthy()
  })
})
