// Exactly the eight tags in Lab10. The lookup never inspects paragraph text.
const ids = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2', 'D1', 'D2']
const label = id => Number('BC'.includes(id[0]))

function choose(prefix, start) {
  if (prefix.length === 4) return [prefix]
  const rows = []
  for (let i = start; i <= ids.length - (4 - prefix.length); i++) {
    rows.push(...choose([...prefix, ids[i]], i + 1))
  }
  return rows
}
const splits = choose([], 0)

export const oneVotes = train => train.filter(label).length

export function splitAt(number, tie = 0) {
  if (tie !== 0 && tie !== 1) throw RangeError('invalid tie label')
  if (!Number.isInteger(number) || number < 1 || number > splits.length) throw RangeError('invalid split')
  const train = [...splits[number - 1]]
  const lookup = new Map(train.map(id => [id[0], label(id)]))
  const ones = oneVotes(train)
  const fallback = ones === train.length / 2 ? tie : Number(ones > train.length / 2)
  const checks = ids.filter(id => !train.includes(id)).map(id => {
    const truth = label(id)
    const guess = lookup.get(id[0]) ?? fallback
    return { id, truth, guess, lookup: lookup.has(id[0]), correct: guess === truth }
  })
  const shared = checks.filter(r => r.lookup).map(r => r.id[0])
  return { case: number, train, shared, fallback, checks, correct: checks.filter(r => r.correct).length }
}
