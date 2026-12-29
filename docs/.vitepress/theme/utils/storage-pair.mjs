export function storagePair(rows, index) {
  const row = rows[index]
  if (!row) throw new RangeError('缺少观察时点')
  if (row.phase === 'initialized') return null
  const other = 3 - row.update
  const dest = rows.findIndex(r => r.phase === row.phase && r.update === other)
  if (dest === -1) throw new RangeError('缺少同阶段的另一条记录')
  const delta = (rows[dest].union - row.union) * (other === 2 ? 1 : -1)
  return { index: dest, other, delta: delta || 0 }
}
