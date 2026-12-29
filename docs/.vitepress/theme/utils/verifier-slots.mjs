function orders(items) {
  if (!items.length) return [[]]
  return items.flatMap(x => orders(items.filter(y => y !== x)).map(xs => [x, ...xs]))
}

const all = orders(['甲', '乙', '丙', '丁'])

export function selectionCounts(n, scoreB) {
  if (!Number.isInteger(n) || n < 1 || n > 4 || ![1, 2, 3].includes(scoreB)) {
    throw new RangeError('请选择抽取张数和乙的分数')
  }
  const scores = new Map([['甲', 2], ['乙', scoreB]])
  const result = { seen: 0, won: 0, lost: 0, empty: 0, total: all.length, example: '' }
  for (const order of all) {
    const drawn = order.slice(0, n)
    const candidates = drawn.filter(k => scores.has(k))
    const chosen = candidates.reduce((best, k) => !best || scores.get(k) > scores.get(best) ? k : best, null)
    if (drawn.includes('甲')) result.seen++
    if (!chosen) result.empty++
    else if (chosen === '甲') result.won++
    else if (drawn.includes('甲')) {
      result.lost++
      if (!result.example) result.example = drawn.join('、')
    }
  }
  return result
}
