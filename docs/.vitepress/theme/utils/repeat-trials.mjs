// Direct allocation, independent of the one-at-a-time Python implementation.
export const lastMove = 110

export function distribution(step) {
  if (!Number.isInteger(step) || step < 0 || step > lastMove) {
    throw new RangeError('移动次数应为 0 到 110 的整数')
  }
  const bins = Array(11).fill(0)
  const row = []
  for (let i = 0; i < 70; i++) {
    const start = i < 5 ? 7 : 8
    const prior = i < 5 ? 7 * i : 35 + 8 * (i - 5)
    const donated = Math.min(start, Math.max(0, step - prior))
    // Even at the last step, the receiving end only reaches question 16.
    const received = Math.min(2, Math.max(0, step - 2 * (69 - i)))
    const correct = start - donated + received
    row.push(correct)
    bins[correct]++
  }
  const total = row.reduce((s,n) => s+n, 0)
  const score = total / 700
  const dispersion = row.reduce((s,n) => s + (70 * n - total) ** 2, 0)
  return {
    bins, row, total, percent: (100 * score).toFixed(1),
    task: (10 * Math.sqrt(dispersion / (70 ** 3 * 69))).toFixed(4),
    attempt: (100 * Math.sqrt(score * (1 - score) / 700)).toFixed(4),
    description: bins.map((n,k) => n > 0 ? n + ' 题各对 ' + k + ' 次' : '').filter(Boolean).join('，')
  }
}
