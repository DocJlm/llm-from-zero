// Only the eight reference targets from Lab23, with BOS and no EOS.
const words = ['BOS', '我', '学', 'AI', '。', '你', '用', 'AI', '。']
const bytes = new TextEncoder().encode(words.slice(1).join('')).length

function probability(target, context) {
  if (target === '。') return context.slice(-3).includes('我') ? .9 : .4
  return { 我: .65, 学: .60, AI: .75, 你: .03, 用: .25 }[target]
}

export function windowScores(stride) {
  if (!Number.isInteger(stride) || stride < 1 || stride > 4) throw new RangeError('步长应在 1 至 4 之间')
  const rows = words.slice(1).map((target, index) => {
    const pos = index + 1
    // The earliest window containing a position takes responsibility for it.
    const start = Math.max(0, Math.ceil((pos - 3) / stride) * stride)
    const end = Math.min(start + 4, words.length)
    const context = words.slice(start, pos)
    const p = context.length ? probability(target, context) : null
    return { pos, target, start, end, context, p, nll: p === null ? null : -Math.log(p) }
  })
  const missing = rows.filter(row => row.p === null).map(row => row.pos)
  const scored = rows.length - missing.length
  const total = rows.reduce((s,row) => s + (row.nll ?? 0), 0)
  const mean = total / scored
  return { rows, missing, scored, total, mean, ppl: Math.exp(mean),
    bpb: missing.length ? null : total / (Math.LN2 * bytes), bytes }
}
