// One head, one value component. The two observations at position 4 are distinct.
export function jointEntries(factor) {
  if (![1, 2, 4, 8].includes(factor)) throw new RangeError('无效权重')
  const terms = [
    ['第一遍', 1, 2, 1],
    ['第一遍', 3, 4, 1],
    ['第一遍', 4, 6, 1],
    ['第二遍', 4, 10, factor],
    ['第二遍', 5, 18, 1]
  ]
  const total = terms.reduce((s, t) => s + t[3], 0)
  const sum = terms.reduce((s, t) => s + t[2] * t[3], 0)
  const rows = terms.map(([pass, position, value, weight]) =>
    ({ pass, position, value, weight, share: weight / total }))
  return { rows, total, sum, output: sum / total }
}

// No padding. Deliberately rank later groups higher to make the omitted positions predictable.
export function groupedEntries(count) {
  if (!Number.isSafeInteger(count) || count < 1) throw new RangeError('需要正整数')
  const complete = Math.floor((count - 1) / 4)
  const keep = Math.min(511, complete)
  const current = count - 4 * complete
  const used = keep * 4 + current
  return { complete, keep, current, used, empty: 2048 - used, skipped: (complete - keep) * 4 }
}
