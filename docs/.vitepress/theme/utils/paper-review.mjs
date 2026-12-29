// The original sheet has three passes. Toggle one contested grade and
// one incomplete submission without changing their delivery statuses.
export const q06Choices = ['原判通过', '改判未过', '暂不判']
export const e12Choices = ['原判未过', '暂不判']
export function reviewSheet(q06, e12) {
  if (![0,1,2].includes(q06) || ![0,1].includes(e12)) throw new RangeError('Unknown review choice')
  const open = [...(q06===2 ? ['Q06'] : []), ...(e12===1 ? ['E12'] : [])]
  const accepted = q06===0 ? ['Q05','Q06','E11'] : ['Q05','E11']
  const low = accepted.length
  const high = low + Number(q06===2)
  return {
    open, accepted, graded: 12-open.length, low, high,
    delivery: low===high ? low+' / 12' : low+' / 12 至 '+high+' / 12',
    why: q06===2
      ? 'Q06 交付完整，判定会影响有效数。两种结果都要留着。'
      : e12===1
        ? 'E12 仍待评分，但它因限长中断。即使内容改判通过，也进不了本次有效交付。'
        : q06===1
          ? '改判只影响 Q06。交付仍有 11 份，符合两项条件的少了 1 份。'
          : '原评分把 Q06 的“是否符合预期”算作检查内容。E12 的内容能判，交付却不完整。'
  }
}
