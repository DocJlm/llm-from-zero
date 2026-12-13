// One tick moves 1/60 of the total to T1. Each remaining task gets (60-tick)/120.
// Count in units of 1/360 so that ties and bounds never depend on rounded display values.
export const weightTicks = 60
export const totalUnits = 360

export function percentage(units) {
  return Number((units * 100 / totalUnits).toFixed(2)) + '%'
}

export function scorePaper(tick, missing) {
  if (!Number.isInteger(tick) || tick < 0 || tick > weightTicks || typeof missing !== 'boolean')
    throw new RangeError('请用 0 到 60 的整数刻度，并指定是否缺少 T3。')
  const weights = [6*tick, 3*(60-tick), 3*(60-tick)]
  const papers = [[6,1,1],[3,2,2]].map(([a,b,c], i) => {
    const first = tick*a
    const second = (60-tick)*b
    const third = missing ? 0 : (60-tick)*c
    const low = first + second + third
    const high = low + (missing ? weights[2] : 0)
    return {
      name:['甲','乙'][i], first, second, third, low, high,
      label:low===high ? percentage(low) : percentage(low)+' – '+percentage(high)
    }
  })
  const [a,b] = papers
  let verdict
  if (a.low > b.high) verdict = '甲领先'
  else if (b.low > a.high) verdict = '乙领先'
  else if (a.low === a.high && a.low === b.low && b.low === b.high) verdict = '两者同分'
  else verdict = '还无法排定名次'
  return { weights, papers, verdict }
}
