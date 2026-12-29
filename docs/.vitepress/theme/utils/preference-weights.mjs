export function inspectPair(data, mode, which) {
  if (![0,1].includes(mode) || ![0,1,2,3].includes(which)) throw new RangeError('未知的权重或比较对')
  const row = data.results[mode]
  const term = data.pairs[which]
  const initial = data.initialMargins?.[which]
  const final = row.margins?.[which]
  return { row, term, partial: term * row.weights[which], initial, final }
}
