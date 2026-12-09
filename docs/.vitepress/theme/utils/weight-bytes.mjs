export function storageTotals(rows, selected) {
  const ids = new Set(selected)
  if (ids.size !== selected.length || new Set(rows.map(r => r.key)).size !== rows.length) {
    throw new RangeError('duplicate entry')
  }
  const included = rows.filter(r => ids.has(r.key))
  if (included.length !== ids.size) throw new RangeError('unknown component')
  const totals = { files:0, tensors:0, elements:0, header:0, payload:0, bf16:0, f32:0 }
  for (const row of included) {
    const width = {BF16:2, F32:4}[row.dtype]
    if (!width || row.payload !== width * row.elements) throw new RangeError('inconsistent width')
    for (const key of ['files','tensors','elements','header','payload']) {
      if (!Number.isSafeInteger(row[key]) || row[key]<0) throw new RangeError('invalid count')
      totals[key] += row[key]
    }
    totals[row.dtype.toLowerCase()] += row.payload
  }
  totals.bytes = totals.payload + totals.header
  totals.twoBytes = 2 * totals.elements
  if (Object.values(totals).some(n => !Number.isSafeInteger(n))) throw new RangeError('unsafe total')
  return totals
}
