// Four frozen grades from Lab92's H01. Both rankings contain each item exactly once.
export const mappings = [
  { id: 'linear', name: '线性', values: [3, 2, 1, 0] },
  { id: 'exp2_minus_one', name: '指数', values: [7, 3, 1, 0] },
  { id: 'binary', name: '只看相关', values: [1, 1, 1, 0] }
]
export const pairs = ['CDAB', 'DACB']

export function rankGain(order, rule, cutoff) {
  const spec = mappings.find(m => m.id === rule)
  if (!spec || !Number.isInteger(cutoff) || cutoff < 1 || cutoff > 4) throw RangeError('unknown evaluation setting')
  const ideal = 'ABCD'
  if (typeof order !== 'string' || [...order].sort().join('') !== ideal) throw RangeError('expected A B C D once each')
  const {values} = spec
  const rows = [...order].map((doc, index) => {
    const gain = values[ideal.indexOf(doc)]
    const included = index < cutoff
    const value = included ? gain / Math.log2(index + 2) : 0
    return { doc, gain, included, value, fraction: value / values[0] }
  })
  const dcg = rows.reduce((s, r) => s + r.value, 0)
  const idcg = values.slice(0, cutoff).reduce((s, g, i) => s + g / Math.log2(i + 2), 0)
  return { rows, dcg, idcg, ndcg: dcg / idcg }
}
