// Original teaching arithmetic. No model inference, QK scoring or GPU kernels.
export const VIDEO_MODES = { text: '只给文字', replace: '替换首视频位置', concat: '额外图像通道' }
export function boundaries(q, shift = 1) {
  if (![5, 8, 16].includes(q) || ![1, 7, 17].includes(shift)) throw Error('Unsupported teaching grid')
  return Array.from({ length: q + 1 }, (_, i) => {
    const t = (q - i) / q
    return shift * t / (1 + (shift - 1) * t)
  })
}
export function conditionState({ mode, frame, step, q, shift }) {
  if (!(mode in VIDEO_MODES) || !Number.isInteger(frame) || frame < 0 || frame > 12) throw Error('Invalid frame or mode')
  const times = boundaries(q, shift)
  if (!Number.isInteger(step) || step < 0 || step > q) throw Error('Invalid solver boundary')
  const first = frame === 0, supplied = first && mode === 'concat'
  return { times, t: times[step], next: times[step + 1] ?? null, calls: step,
    frameTime: frame / 10, video: first ? (mode === 'replace' ? '干净条件图' : '固定纯噪声占位') : '当前带噪未来帧',
    image: supplied ? '条件图的RGB' : '全零', mask: supplied ? 1 : 0,
    modelTime: first ? (mode === 'replace' ? 0 : 1) : times[step],
    terminal: step === q, futureFramesUpdatedPerCall: 12, outputFrames: 13 }
}
export function localWindow(query, width) {
  if (!Number.isInteger(query) || query < 0 || query > 8 || ![1, 3, 5].includes(width)) throw Error('Invalid window')
  const half = (width - 1) / 2, center = Math.min(8 - half, Math.max(half, query))
  return Array.from({ length: width }, (_, i) => center - half + i)
}
export function mergeBlocks(query, width, selected) {
  if (!Array.isArray(selected) || selected.some(i => !Number.isInteger(i) || i < 0 || i > 8)) throw Error('Invalid selected block')
  const dynamic = [...new Set(selected)].sort((a, b) => a - b), window = localWindow(query, width)
  return { dynamic, window, union: [...new Set([...dynamic, ...window])].sort((a, b) => a - b),
    intersection: dynamic.filter(i => window.includes(i)) }
}
