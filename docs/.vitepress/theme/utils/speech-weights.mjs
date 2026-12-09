// Three invented counts. Units are edit operations per reference word.
export function compareSpeechErrors(copies, basis) {
  if (!Number.isInteger(copies) || copies < 1 || copies > 5) throw new RangeError('copies')
  if (!['language', 'word'].includes(basis)) throw new RangeError('basis')
  const groups = [
    { name: '甲', words: 100, a: 3, b: 1 },
    { name: '乙', words: 100, a: 3, b: 1 },
    { name: '丙', words: 10 * copies, a: 0, b: 2 * copies }
  ]
  const total = key => groups.reduce((n, row) => n + row[key], 0)
  const words = total('words')
  const score = key => {
    const rates = groups.map(row => 100 * row[key] / row.words)
    const edits = total(key)
    const numerator = basis === 'language' ? rates.reduce((sum, x) => sum + x, 0) : 100 * edits
    const denominator = basis === 'language' ? groups.length : words
    return { rates, edits, numerator, percent: numerator / denominator }
  }
  const a = score('a')
  const b = score('b')
  const verdict = a.numerator === b.numerator ? '两者相同' : a.numerator < b.numerator ? 'A 较低' : 'B 较低'
  return { groups, words, a, b, verdict }
}
