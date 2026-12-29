export const capacities = [0.5, 1, 2, 4, 8]
export const bandwidths = [25, 50, 100, 200, 400]

// Use microseconds throughout. These sizes and ceilings are hypothetical.
export function serialRoofline(peak, bandwidth) {
  if (!capacities.includes(peak) || !bandwidths.includes(bandwidth)) {
    throw new RangeError('请选择题中给出的两项上界')
  }
  const rows = [[200, 100], [2000, 10]].map(([millionFlops, megabytes], i) => {
    const compute = millionFlops / peak
    const transfer = megabytes * 1000 / bandwidth
    return { name: i ? 'B' : 'A', compute, transfer, lower: Math.max(compute, transfer) }
  })
  const [a, b] = rows
  const serial = a.lower + b.lower
  const pooled = Math.max(a.compute + b.compute, a.transfer + b.transfer)
  return { rows, serial, pooled, gap: serial - pooled, scale: Math.max(a.lower, b.lower) }
}
export const ms = us => Number((us / 1000).toFixed(4)) + ' ms'
