// Integer counts compatible with the rounded rates in phi-1, Table 3.
// Each group is [number of tasks, original passes, passes after retraining].
export const experiments = [
  { threshold:'0.95', groups:[[71,58,53],[93,25,30]] },
  { threshold:'0.90', groups:[[93,59,48],[71,24,26]] },
  { threshold:'0.85', groups:[[106,66,56],[58,17,20]] },
  { threshold:'0.80', groups:[[116,69,61],[48,14,13]] }
]

export function overlapRange([n, a, b]) {
  return { min: Math.max(0, a + b - n), max: Math.min(a, b) }
}

export function pairedCounts(group, both) {
  const [n, a, b] = group
  const { min, max } = overlapRange(group)
  if (!Number.isInteger(both) || both < min || both > max) throw new RangeError('Impossible overlap')
  const lost = a - both
  const gained = b - both
  return { both, lost, gained, neither: n - a - gained, changes: lost + gained }
}
