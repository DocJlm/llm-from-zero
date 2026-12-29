// Each draw consumes one document in order. Budget 256 can stop mid-document.
export function mixtureEvents({ documents, draws }, plan) {
  const ids = draws[plan]
  if (!Array.isArray(ids)) throw new RangeError('Unknown draw order')
  const events = []
  const seen = new Set()
  const totals = { concept: 0, code: 0, qa: 0 }
  for (const id of ids) {
    const { text, domain } = documents[id]
    const tokens = [...text, 'EOS']
    for (const [offset, target] of tokens.entries()) {
      if (events.length === 256) break
      const key = id + '/' + offset
      const fresh = !seen.has(key)
      seen.add(key)
      totals[domain]++
      events.push({
        id, offset, target, input: offset ? tokens[offset - 1] : 'BOS',
        fresh, unique: seen.size, counts: { ...totals }
      })
    }
  }
  if (events.length !== 256) throw new RangeError('Incomplete record')
  return events
}
