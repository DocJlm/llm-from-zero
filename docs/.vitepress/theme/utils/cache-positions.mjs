// Position labels are absolute, not indices into the returned or retained view.
export const schedules = Object.freeze(['3+2+1+1','2+3+2'])
const span = (start,end) => Array.from({ length:end-start },(_,i)=>start+i)

export function cachePositions(plan, query, windowed) {
  if (!schedules.includes(plan) || !Number.isInteger(query) || query<0 || query>6 || typeof windowed!=='boolean')
    throw new RangeError('请选择已检查的分块、位置和注意力规则')
  let start = 0, end = 0
  for (const n of plan.split('+').map(Number)) {
    start = end
    end += n
    if (query < end) break
  }
  const left = p => windowed ? Math.max(0,p-3) : 0
  const visible = span(left(query),query+1)
  const returned = span(left(start),end)
  const kept = span(left(end),end)
  const states = span(0,12).map(i=>{
    if(i>=end) return '未写'
    if(i>query) return '未来'
    return i<left(query) ? '窗外' : '可见'
  })
  // 2 sequences, 2 KV heads, 4+3 channels, float64.
  const bytes = 2 * 2 * (4+3) * 8
  return { start, end, states, visible, returned, kept,
    retainedBytes:bytes*kept.length, backingBytes:bytes*returned.length }
}
