// Deterministic teaching example. Times are on one client clock, in milliseconds.
export function stopPlayback({ decision, queued, flush, rejectOld }) {
  for(const [value, min, max] of [[decision, 60, 400], [queued, 0, 480]]) {
    if(!Number.isInteger(value) || value < min || value > max || value % 20)
      throw new RangeError('Use whole 20 ms frames inside the specified range')
  }
  if(typeof flush !== 'boolean' || typeof rejectOld !== 'boolean')
    throw new TypeError('Choose both buffer policies')
  const deviceEnd = decision + 40
  const tailEnd = deviceEnd + (flush ? 0 : queued)
  const arrival = decision + 100
  const lateStart = rejectOld ? null : Math.max(tailEnd, arrival)
  const last = rejectOld ? tailEnd : lateStart + 60
  const gap = rejectOld ? 0 : lateStart - tailEnd
  const segments = [
    ['decision', 0, decision],
    ['device', decision, deviceEnd],
    ['buffer', deviceEnd, tailEnd],
    ['gap', tailEnd, tailEnd + gap],
    ['late', lateStart ?? last, last]
  ].map(([key, start, end])=>({key, start, end, duration:end-start}))
  return { decision, arrival, tailEnd, lateStart, last, gap, audible:last-gap, segments }
}
