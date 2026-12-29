// Read patterns from the input towards the output, but trace one query back to the input.
export function traceSources(pattern, group, position) {
  if (!['LL', 'GL', 'LG', 'GG', 'LLL'].includes(pattern) ||
      !['single', 'isolated', 'leaking_global'].includes(group) ||
      (group !== 'single' && pattern !== 'GL') ||
      !Number.isInteger(position) || position < 0 || position > 6) {
    throw new RangeError('Expected one of the seven Lab44 runs and an output position from 0 to 6')
  }
  let queries = [position]
  const rows = []
  for (let i = pattern.length - 1; i >= 0; i--) {
    const kind = pattern[i]
    const keepApart = group === 'isolated' || (group === 'leaking_global' && kind !== 'G')
    const keys = new Set()
    for (const t of queries) {
      const first = Math.max(kind === 'G' ? 0 : t - 2, keepApart && t >= 3 ? 3 : 0)
      for (let j = first; j <= t; j++) keys.add(j)
    }
    queries = Array.from(keys).sort((a, b) => a - b)
    rows.push({layer: i + 1, kind, keys: queries})
  }
  return rows
}
