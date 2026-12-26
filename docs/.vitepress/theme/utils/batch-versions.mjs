// Each row is a batch, using one frozen sampling snapshot throughout.
// At a shared boundary, a completed update is visible to a new sampler.
export function schedule(overlap, refresh, update) {
  if (typeof overlap !== 'boolean') throw new TypeError('Choose whether the stages overlap')
  if (![1, 2, 3].includes(refresh)) throw new RangeError('Refresh every 1, 2 or 3 batches')
  if (![12, 20, 28].includes(update)) throw new RangeError('Updates take 12, 20 or 28 seconds')

  const rows = []
  let sampled = 17
  for (let i = 0; i < 5; i++) {
    const last = rows[i - 1]
    const start = last ? (overlap ? last.ready : last.end) : 0
    const ready = start + 20
    const train = Math.max(ready, last?.end ?? 0)
    const renewed = i % refresh === 0
    if (renewed) sampled = 17 + rows.filter(row => row.end <= start).length
    const current = 17 + i
    rows.push({
      number: i + 1, start, ready, train, end: train + update, renewed,
      sampled, current, gap: current - sampled, wait: train - ready
    })
  }
  const seconds = rows[rows.length - 1].end
  const devices = overlap ? 8 : 4
  return {
    rows, seconds, devices, reserved: devices * seconds,
    maxGap: Math.max(...rows.map(row => row.gap))
  }
}
