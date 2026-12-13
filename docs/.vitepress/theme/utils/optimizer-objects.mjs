export function formatMagnitude(x) {
  if (!Number.isFinite(x) || x < 0) throw new RangeError('需要非负的有限数')
  if (x === 0) return '0'
  if (x < 1e-9 || x >= 1000) return x.toExponential(2)
  return x.toFixed(2 - Math.floor(Math.log10(x)))
}

export function inspectUpdate(trial, layer, projection) {
  if (![0, 1].includes(layer) || !['q','k','v','o'].includes(projection)) {
    throw new RangeError('没有这个投影')
  }
  const lookup = new Map(trial.rows.map(r => [r.key, r]))
  if (lookup.size !== 16 || trial.rows.length !== 16) throw new Error('矩阵记录不完整')
  const pair = ['A', 'B'].map(label => {
    const item = lookup.get(layer + projection + label)
    if (!item || typeof item.tracked !== 'boolean') throw new Error('缺少矩阵或登记信息')
    return { label, size:item.shape.join(' × '), tracked:item.tracked,
             gradient:formatMagnitude(item.gradient), change:formatMagnitude(item.change) }
  })
  return { pair, tracked:trial.rows.filter(r => r.tracked).length,
    nonzero:trial.rows.filter(r => r.gradient > 0).length,
    updated:trial.rows.filter(r => r.change > 0).length }
}
