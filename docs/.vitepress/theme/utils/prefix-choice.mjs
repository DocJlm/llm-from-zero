// IDs and probabilities are fixed for the first choice after 我在学 in lesson 102.
export const candidates = [
  { id: 4, text: 'Python', count: 55 },
  { id: 5, text: '数学', count: 30 },
  { id: 8, text: '英语', count: 10 },
  { id: 6, text: '。', count: 5 }
].map((item, i, all) => {
  const end = all.slice(0, i + 1).reduce((n, row) => n + row.count, 0)
  return { ...item, start: end - item.count + 1, end }
})

export function comparePrefixes(targetId, method, ticket) {
  const target = candidates.find(row => row.id === targetId)
  if (![4, 5].includes(targetId)) throw new RangeError('没有这句训练原文')
  if (!['greedy', 'ticket'].includes(method)) throw new RangeError('请选择一种生成方式')
  if (!Number.isInteger(ticket) || ticket < 1 || ticket > 100) throw new RangeError('签号应为 1 到 100 的整数')
  const chosen = method === 'greedy'
    ? candidates.reduce((a, b) => a.count >= b.count ? a : b)
    : candidates.find(row => ticket <= row.end)
  return { target, chosen, same: target === chosen }
}
