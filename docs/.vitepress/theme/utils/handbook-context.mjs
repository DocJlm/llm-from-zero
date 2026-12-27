// Synthetic, inclusive sizes for the three complete extracts in lesson 104.
// No tokenizer, network request, or generated reply is involved.
const documents = {
  v1: { label: '课程安排 v1', cost: 24, text: '本期练习讲评在周四 19:00。' },
  v2: { label: '课程安排 v2', cost: 32, text: '本期练习讲评在周五 19:30，替代 v1。' },
  form: { label: '报名说明', cost: 14, text: '填写姓名与联系方式。' }
}

export const rankings = [
  { label: 'v1 在前', ids: ['v1', 'v2', 'form'] },
  { label: 'v2 在前', ids: ['v2', 'v1', 'form'] },
  { label: '漏掉 v2', ids: ['v1', 'form'] }
]

export function assembleHandbook(order, limit) {
  if (!Number.isInteger(order) || !rankings[order]) throw new RangeError('请选择一种检索结果')
  if (!Number.isSafeInteger(limit) || limit < 0) throw new RangeError('资料预算应为非负整数')
  let used = 0
  const rows = rankings[order].ids.map(id => {
    const item = documents[id]
    const kept = item.cost <= limit - used
    if (kept) used += item.cost
    return { ...item, id, kept, left: limit - used }
  })
  const included = rows.filter(r => r.kept)
  const current = rows.find(r => r.id === 'v2')
  const outcome = !current ? 'missing' : current.kept ? 'present' : 'skipped'
  return { rows, included, used, limit, outcome }
}
