// Original teaching model. Source/version scope is documented in Lab113/seed-vision-v1.
export const frameTokenOptions = [640, 512, 384, 256, 160, 128]
export const fpsOptions = [1, 2, 5]
function integer(value, low, high, label) {
  if (!Number.isInteger(value) || value < low || value > high) throw new RangeError(label)
  return value
}
export function visionBudget({ fps = 2, frameTokens = 640, overhead = 0, seconds = 120, phaseMs = 0, eventStartMs = 280, eventDurationMs = 80, budget = 81920 } = {}) {
  if (!fpsOptions.includes(fps) || !frameTokenOptions.includes(frameTokens)) throw new RangeError('sampling preset')
  integer(overhead, 0, 16, 'overhead'); integer(seconds, 1, 600, 'seconds')
  integer(budget, 1, 1000000, 'budget'); integer(eventDurationMs, 1, 1000, 'event duration')
  integer(eventStartMs, 0, 1000 - eventDurationMs, 'event start')
  const periodMs = 1000 / fps
  integer(phaseMs, 0, periodMs - 1, 'phase')
  const perFrame = frameTokens + overhead
  const requestedFrames = Math.ceil((seconds * 1000 - phaseMs) / periodMs)
  const maximumFrames = Math.floor(budget / perFrame)
  const keptFrames = Math.min(requestedFrames, maximumFrames)
  const firstSecond = []
  for (let i = 0; i < keptFrames && phaseMs + i * periodMs < 1000; i++) {
    const timeMs = phaseMs + i * periodMs
    firstSecond.push({ timeMs, hit: eventStartMs <= timeMs && timeMs < eventStartMs + eventDurationMs })
  }
  return { perFrame, requestedFrames, maximumFrames, keptFrames,
    tokensNeeded: requestedFrames * perFrame, tokensUsed: keptFrames * perFrame,
    allPlannedFramesFit: keptFrames === requestedFrames,
    lastKeptTimeMs: keptFrames ? phaseMs + (keptFrames - 1) * periodMs : null,
    eventStartMs, eventEndMs: eventStartMs + eventDurationMs, firstSecond,
    hitTimesMs: firstSecond.filter(x => x.hit).map(x => x.timeMs) }
}

const imageGroups = [
  ['text', 0, 3, '前文'], ['noisy', 3, 5, '前图噪声'], ['clean', 5, 7, '前图干净VAE'],
  ['vit', 7, 9, '前图ViT'], ['text', 9, 12, '后文'], ['noisy', 12, 14, '当前图噪声']
]
const videoGroups = [
  ['text', 0, 4, '前文'], ['video', 4, 8, '前组带噪帧'], ['text', 8, 10, '动作文字'], ['video', 10, 14, '当前带噪帧组']
]
export function maskSlots(mode) {
  const groups = mode === 'image' ? imageGroups : mode === 'video' ? videoGroups : null
  if (!groups) throw new RangeError('mask mode')
  return groups.flatMap(([kind, start, stop, label], group) =>
    Array.from({ length: stop - start }, (_, local) => ({ index: start + local, group, kind, label: `${label}${local + 1}` })))
}
export function maskEdge(mode, query, key, sameDocument = true) {
  const slots = maskSlots(mode)
  integer(query, 0, 13, 'query'); integer(key, 0, 13, 'key')
  if (typeof sameDocument !== 'boolean') throw new RangeError('document identity')
  if (!sameDocument) return { allowed: false, reason: '两条样本分开打包：位置靠前也不能跨样本读取。' }
  const q = slots[query], k = slots[key]
  if (q.group === k.group && q.kind !== 'text') return { allowed: true, reason: '同一视觉块内部双向可见；视频模式的一个块可以包含一组帧。' }
  if (key > query) return { allowed: false, reason: '它属于后面的内容，当前查询不能提前读取。' }
  if (mode === 'image' && k.kind === 'noisy' && q.group !== k.group)
    return { allowed: false, reason: '图文模式移除前图的临时噪声列；后文应读取干净图像上下文。' }
  return { allowed: true, reason: mode === 'video' && k.kind === 'video'
    ? '视频模式允许以前组的带噪表示为条件；它不使用图文模式的去噪声列规则。'
    : '这是同一样本中已经允许读取的前文或当前位置。' }
}
export function maskGrid(mode, sameDocument = true) {
  return Array.from({ length: 14 }, (_, q) => Array.from({ length: 14 }, (_, k) => maskEdge(mode, q, k, sameDocument).allowed ? 1 : 0))
}

export function flowSchedule(points = 50, shift = 3, lowerPercent = 40) {
  integer(points, 2, 200, 'time points'); integer(shift, 1, 8, 'shift'); integer(lowerPercent, 0, 99, 'CFG lower bound')
  const rows = Array.from({ length: points }, (_, index) => {
    const remaining = points - 1 - index
    const rawNumerator = shift * remaining
    const rawDenominator = points - 1 + (shift - 1) * remaining
    let a = rawNumerator, b = rawDenominator
    while (b) [a, b] = [b, a % b]
    const numerator = rawNumerator / a, denominator = rawDenominator / a
    const update = index < points - 1
    // Integer cross-products define the exact mathematical boundary in this teaching model.
    const guided = update && 100 * numerator > lowerPercent * denominator
    return { index, numerator, denominator, t: numerator / denominator, update, guided }
  })
  const updates = points - 1, guidedUpdates = rows.filter(row => row.guided).length
  return { points, shift, lowerPercent, updates, guidedUpdates,
    textConditionForwards: updates + guidedUpdates,
    twoConditionForwards: updates + 2 * guidedUpdates, rows }
}
