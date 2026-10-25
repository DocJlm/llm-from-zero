import reference from '../data/beat-preservation-clock.json' with { type: 'json' }

export const CLOCK_METHODS = Object.freeze({
  physical: { label: '按真实秒数换算', key: 'physical_seconds', explanation: '先用帧号除以12得到秒，再乘50并取最近的控制位置；正好一半时向上取。' },
  endpoints: { label: '把两端索引硬对齐', key: 'endpoints_47_to_199', explanation: '把视频的0、47对到声音的0、199。两个最后位置的起始时刻不同，这会改动实际时间比例。' },
  indices: { label: '直接使用相同索引', key: 'wrong_same_index', explanation: '把第j帧直接放到第j个声音位置。两边每秒的位置数不同，索引相同不表示时刻相同。' }
})
export const CLOCK_REFERENCE = reference
function integer(x, lo, hi) { if (!Number.isInteger(x) || x < lo || x > hi) throw Error('Invalid discrete clock input') }
export function clockPosition(frame, method) {
  integer(frame, 0, 47)
  if (!Object.hasOwn(CLOCK_METHODS, method)) throw Error('Unknown clock mapping')
  const index = method === 'physical' ? Math.floor((2 * frame * 50 + 12) / 24)
    : method === 'endpoints' ? Math.floor((2 * frame * 199 + 47) / 94) : frame
  const videoTime = frame / 12, audioTime = index / 50
  const deltaMs = (audioTime - videoTime) * 1000
  return { frame, index, videoTime, audioTime, deltaMs: Math.abs(deltaMs) < 1e-10 ? 0 : deltaMs }
}
export function clockState(template, frame, method) {
  integer(template, 0, reference.templates.length - 1)
  const current = clockPosition(frame, method), events = reference.templates[template].map(j => clockPosition(j, method))
  const y = events.some(e => e.frame === frame) ? 20 : events.some(e => Math.abs(e.frame - frame) === 1) ? 12 : 4
  return { current, events, y, image: reference.frameAssets[String(y)], touching: y === 20,
    stats: reference.methods[CLOCK_METHODS[method].key] }
}
export function formatClock(n, digits = 3) { if (!Number.isFinite(n)) throw Error('Nonfinite display'); return Number(n.toFixed(digits)).toString() }
export function caseId(task, variant) {
  integer(task, 0, 7)
  if (!['correct', 'copy', 'silence', 'late', 'extra', 'half', 'background', 'timed', 'pooled'].includes(variant)) throw Error('Unknown audio example')
  return `t${task}-${variant}`
}
export const AUDIO_METRICS = [
  ['events', '事件数量', '每条短音轨中的事件数都要正确。'],
  ['onset', '起点时刻', '在事件数正确的前提下，起点误差不超过20毫秒。'],
  ['order', '先后顺序', '按实际起点排序的声音类别应与目标一致。'],
  ['peaks', '峰值幅度', '误差不超过目标峰值的10%加0.005。'],
  ['background', '背景目标', '背景轨的均方根误差不超过0.003；去背景时目标为0。'],
  ['preservation', '非目标保留', '编辑时，非目标控制与编辑窗外波形误差均不超过0.005。'],
  ['target_waveform', '完整波形', '整个WAV的均方根误差不超过0.015。']
]
export function metricRows(example) {
  return AUDIO_METRICS.map(([key, label, explanation]) => ({ key, label, explanation,
    passed: key === 'preservation' && !example.result.preservation_applicable ? null : Boolean(example.result.conditions[key]) }))
}
export function stepPath(values, channel) {
  integer(channel, 0, 3)
  if (!Array.isArray(values) || values.length !== 200 || values.some(x => !Number.isFinite(x))) throw Error('Invalid measured curve')
  const low = -.005, high = channel === 3 ? .105 : .26
  const y = n => 5 + (high - n) / (high - low) * 80
  return values.map((v, i) => `${i ? 'L' : 'M'}${(i * 3).toFixed(2)},${y(v).toFixed(3)} L${((i + 1) * 3).toFixed(2)},${y(v).toFixed(3)}`).join(' ')
}
