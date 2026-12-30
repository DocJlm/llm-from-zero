// One 128-target row has label 1 throughout, the other 64 have label 0.
// A assigns (16, 1, 15) / 32 and B is uniform. Each row stays intact.
export const capacities = Object.freeze([5, 8, 16, 32, 64, 65])

export function batchPerplexity(capacity, position) {
  if (!capacities.includes(capacity) || !Number.isInteger(position) || position < 1 || position > 65)
    throw new RangeError('请使用给定批容量和 1 至 65 之间的整数位置')

  const groups = []
  let nll = 0
  let means = 0
  let targets = 0
  for (let first = 1; first <= 65; first += capacity) {
    const last = Math.min(65, first + capacity - 1)
    const size = last - first + 1
    const hot = first <= position && position <= last
    const count = size * 128
    const hard = hot ? 128 : 0
    const total = (count - hard) * Math.log(2) + hard * Math.log(32)
    nll += total
    means += total / count
    targets += count
    groups.push({ first, size, hot, number: groups.length + 1 })
  }

  const active = groups.find(g => g.hot)
  const byBatch = Math.exp(means / groups.length)
  const byTarget = Math.exp(nll / targets)
  return {
    groups, active, targets, byBatch, byTarget, reference: 3,
    batchDenominator: groups.length * active.size,
    flipped: byBatch > 3
  }
}
