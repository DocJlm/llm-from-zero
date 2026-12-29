export function equationPair(records, index) {
  const row = records[index]
  if (!Number.isInteger(index) || !row || row.values.length !== 4 ||
      row.values.some(x => !Number.isFinite(x) || x < 0)) throw new RangeError('请检查验证记录')
  return {
    ...row,
    points: row.values.map((loss, i) => ({
      batch: 4 * i,
      loss: loss.toFixed(4),
      probability: (Math.exp(-loss) * 100).toFixed(2) + '%'
    }))
  }
}
