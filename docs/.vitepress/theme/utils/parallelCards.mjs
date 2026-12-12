// An intentionally small matching problem. Build the feasible orders from the cards.
export function compareCards({ checks, export: order }) {
  if (checks.length !== 6 || order.length !== checks.length ||
      new Set(checks.map(c => c.id)).size !== checks.length ||
      [...order].sort().join() !== '1,2,3,4,5,6') {
    throw Error('Expected six unique IDs and one copy of each row')
  }
  const right = order.map(i => checks[i-1])
  const position = checks.map((_, i) => i)
  const byId = checks.map(a => right.findIndex(b => b.id === a.id))
  const sameWords = []
  function pair(partial) {
    const next = checks[partial.length]
    if (!next) {
      sameWords.push(partial)
      return
    }
    right.forEach((candidate, i) => {
      if (!partial.includes(i) && candidate.word === next.word) pair([...partial, i])
    })
  }
  pair([])
  function view(rows) {
    const links = rows.map((j,i) => ({ left: checks[i], right: right[j], row: j+1 }))
    const hits = key => links.filter(r => r.left[key] === r.right[key]).length
    return { links, word: hits('word'), label: hits('label'), id: hits('id') }
  }
  return { position: view(position), byId: view(byId), sameWords: sameWords.map(view) }
}
