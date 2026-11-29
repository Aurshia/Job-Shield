export interface Span {
  start: number // code-point offsets, as produced by the Python backend
  end: number
  text: string
}

export interface Segment {
  text: string
  itemIndex: number | null // index into the `items` array when this segment is highlighted
}

/**
 * Split `text` into plain and highlighted segments.
 * The backend measures offsets in Unicode code points, JavaScript strings use UTF-16, so we
 * convert through code points. A span is highlighted only if it really matches the text.
 */
export function highlightSegments(text: string, items: Span[]): Segment[] {
  const points = Array.from(text)
  const valid = items
    .map((item, itemIndex) => ({ item, itemIndex }))
    .filter(
      ({ item }) =>
        item.start >= 0 &&
        item.end > item.start &&
        item.end <= points.length &&
        points.slice(item.start, item.end).join('') === item.text,
    )
    .sort((a, b) => a.item.start - b.item.start)

  const segments: Segment[] = []
  let cursor = 0
  for (const { item, itemIndex } of valid) {
    if (item.start < cursor) continue // overlaps one we already used
    if (item.start > cursor) segments.push({ text: points.slice(cursor, item.start).join(''), itemIndex: null })
    segments.push({ text: points.slice(item.start, item.end).join(''), itemIndex })
    cursor = item.end
  }
  if (cursor < points.length) segments.push({ text: points.slice(cursor).join(''), itemIndex: null })
  return segments
}
