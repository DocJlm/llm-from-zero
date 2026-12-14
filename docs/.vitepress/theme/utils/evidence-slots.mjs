// H08 fixes the relevance universe. Changing the third result never changes that denominator.
const groups = { A: 'G1', A_copy: 'G1', B: 'G2', D: 'G3' }
const relevant = new Set(['A', 'A_copy', 'B'])
const relevantGroups = new Set([...relevant].map(id => groups[id]))

function unique(records) {
  const seen = new Set()
  return records.filter(id => {
    if (seen.has(groups[id])) return false
    seen.add(groups[id])
    return true
  })
}

export function evidenceSlots(third) {
  if (!['D', 'B'].includes(third)) throw new RangeError('Expected H08 or its B variant')
  const ranking = ['A', 'A_copy', third]
  const top = ranking.slice(0, 2)
  const row = (label, ids, grouped) => {
    const targets = grouped ? relevantGroups : relevant
    const hits = ids.filter(id => targets.has(grouped ? groups[id] : id)).length
    return { label, ids, fraction: hits + '/' + targets.size }
  }
  return [
    row('按记录取前两条', top, false),
    row('先取两条，再去重', unique(top), true),
    row('先去重，再取两组', unique(ranking).slice(0, 2), true)
  ]
}
