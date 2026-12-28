// Offsets use integer samples. Playback is on the browser clock, independent of the synthesis clock.
export function boundaries(trial) {
  if (trial.status === 'blocked') return []
  const ends = []
  let start = 0
  for (const length of trial.chunk_samples) {
    if (!Number.isSafeInteger(length) || length <= 0) throw Error('分块长度错误')
    ends.push({ start, end: start + length })
    start += length
  }
  if (start !== trial.samples || !ends.length) throw Error('采样点总数不符')
  return ends
}

export function remaining(parts, cursor) {
  if (!Number.isSafeInteger(cursor) || cursor < 0 || cursor > parts.at(-1).end) throw Error('起点超出范围')
  return parts.filter(p => p.end > cursor).map(p => {
    const start = Math.max(cursor, p.start)
    return { start, delay: start - cursor, length: p.end - start }
  })
}

export function playhead(start, seconds, rate, total) {
  return Math.min(total, start + Math.max(0, Math.floor(seconds * rate)))
}

export function matchWave(waves, id, hash) {
  const group = waves.find(w => w.selected === id)
  if (!group || !hash || hash !== group.wav) throw Error('文件与这条记录的 WAV 摘要不同。请核对材料和速度，或用本机播放器独立收听。')
  return group.samples
}
