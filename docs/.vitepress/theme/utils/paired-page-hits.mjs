// Numerators from the two saved CSV files. Individual results are unknown.
// The settings and all 28 cells are checked in research/reading/rag-chunk-order-20261228.py.
const hits = new Map([[1, [69, 71]], [3, [76, 86]], [5, [84, 89]], [10, [91, 93]]])
export const depths = Object.freeze([...hits.keys()])

export function pairedPageHits(depth, shared) {
  if (!hits.has(depth)) throw new RangeError('没有这一档的记录')
  const [method, length] = hits.get(depth)
  const total = 110
  const low = Math.max(0, method + length - total)
  const high = Math.min(method, length)
  const both = shared === undefined ? high : shared
  if (!Number.isInteger(both) || both < low || both > high) throw new RangeError('共同命中数超出范围')
  const methodOnly = method - both
  const lengthOnly = length - both
  const neither = total - both - methodOnly - lengthOnly
  return { total, method, length, low, high, both, methodOnly, lengthOnly, neither,
    different: methodOnly + lengthOnly, gap: length - method }
}
