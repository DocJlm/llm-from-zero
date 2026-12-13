// Original inner products for the first query. The identifiers and facts refer to Lab 89.
export const evidence = [
  { id: 'T01', text: '甲组已更新 8 次', score: 2 },
  { id: 'T03', text: '甲组计划更新 80 次', score: 1 },
  { id: 'T05', text: '甲组调了八回后停止', score: 3 },
  { id: 'T02', text: '乙组已更新 80 次', score: 0 }
]

// Row loss only, before averaging across questions. The positive set is intersected
// with the current candidate set. There are no cached or cross-device candidates.
export function candidateBatch(size, acceptBoth, temperature) {
  if (![1, 2, 4].includes(size) || typeof acceptBoth !== 'boolean' ||
      ![1, 0.5].includes(temperature)) throw new RangeError('请检查批量、正例和温度')
  const included = evidence.slice(0, size)
  const groups = evidence.map((_, i) => Math.floor(i / size))
  const max = Math.max(...included.map(doc => doc.score))
  const weights = included.map(doc => Math.exp((doc.score - max) / temperature))
  const correct = included.map(doc => doc.id === 'T01' || (acceptBoth && doc.id === 'T05'))
  const total = weights.reduce((a, b) => a + b, 0)
  const positive = weights.reduce((a, b, i) => a + (correct[i] ? b : 0), 0)
  const rows = evidence.map((doc, i) => {
    if (i >= size) return { ...doc, active: false, group: groups[i], share: null, gradient: null }
    const share = weights[i] / total
    const target = correct[i] ? weights[i] / positive : 0
    return { ...doc, active: true, group: groups[i], correct: correct[i], share,
             gradient: (share - target) / temperature }
  })
  return { rows, microbatches: evidence.length / size, mass: positive / total,
           loss: Math.log(total) - Math.log(positive) }
}
