function number(value, min, max, integer = false) {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < min || value > max || (integer && !Number.isSafeInteger(value))) throw new RangeError('invalid number')
  return value
}
function dense(values, length, min, max, integer = false) {
  if (!Array.isArray(values) || values.length !== length) throw new RangeError('invalid vector')
  return Array.from({ length }, (_, i) => number(values[i], min, max, integer))
}
export function causalVideoBudget(frames, height, width, bytes = 2) {
  number(frames, 1, 1025, true); number(height, 16, 4096, true); number(width, 16, 4096, true); number(bytes, 1, 8, true)
  if ((frames - 1) % 4 || height % 16 || width % 16) throw new RangeError('shape requires 4n+1 frames and dimensions divisible by 16')
  const latentFrames = (frames - 1) / 4 + 1
  const tokens = latentFrames * (height / 16) * (width / 16)
  const latentScalars = tokens * 48, pixelScalars = frames * height * width * 3
  return { latentFrames, tokens, latentScalars, pixelScalars, scalarRatio: latentScalars / pixelScalars, inverseRatio: pixelScalars / latentScalars, latentMiB: latentScalars * bytes / 2 ** 20 }
}
export function pipelineCost(dit, vae, fixed, ditSpeed, vaeSpeed) {
  number(dit, 0, 1e6); number(vae, 0, 1e6); number(fixed, 0, 1e6); number(ditSpeed, 1, 100); number(vaeSpeed, 1, 100)
  const before = dit + vae + fixed, parts = [dit / ditSpeed, vae / vaeSpeed, fixed], after = parts.reduce((a, b) => a + b, 0)
  return { before, after, parts, speedup: after ? before / after : null }
}
export function timelineEvidence(delay = 0, swap = false, reverse = false, omit = false, correct = false) {
  number(delay, -400, 400, true)
  for (const value of [swap, reverse, omit, correct]) if (typeof value !== 'boolean') throw new TypeError('invalid toggle')
  const visual = [{ id: 0, actor: '甲', time: 500 }, { id: 1, actor: '乙', time: 1500 }, { id: 2, actor: '甲', time: 2500 }]
  const audio = visual.filter(x => !omit || x.id !== 1).map(x => ({ ...x, actor: swap && x.id < 2 ? (x.actor === '甲' ? '乙' : '甲') : x.actor, time: (reverse ? 3000 - x.time : x.time) + delay }))
  const offsets = audio.map(a => a.time - visual[a.id].time).sort((a, b) => a - b)
  const mid = Math.floor(offsets.length / 2)
  const estimate = offsets.length % 2 ? offsets[mid] : (offsets[mid - 1] + offsets[mid]) / 2
  const correction = correct ? estimate : 0
  const rows = visual.map(v => {
    const a = audio.find(x => x.id === v.id), residual = a ? a.time - correction - v.time : null
    const timing = residual !== null && Math.abs(residual) <= 80, identity = Boolean(a && a.actor === v.actor)
    return { id: v.id, visual: v, audio: a ?? null, residual, timing, identity, joint: timing && identity }
  })
  return { visual, audio, rows, estimate, correction, timing: rows.filter(x => x.timing).length, identity: rows.filter(x => x.identity).length, joint: rows.filter(x => x.joint).length, denominator: 3 }
}
export function ratingDistribution(counts) {
  const c = dense(counts, 5, 0, 1e6, true), total = c.reduce((a, b) => a + b, 0)
  return { total, mean: total ? c.reduce((s, n, i) => s + n * (i + 1), 0) / total : null,
    rates: total ? [(c[2] + c[3] + c[4]) / total, (c[3] + c[4]) / total, c[4] / total] : [null, null, null] }
}
export function jointBounds(rates, samePopulation = true) {
  if (typeof samePopulation !== 'boolean') throw new TypeError('invalid population condition')
  const p = dense(rates, 6, 0, 1)
  return samePopulation ? { lower: Math.max(0, p.reduce((s, x) => s + x, 0) - 5), upper: Math.min(...p) } : null
}
export function originalOverlap(shift) {
  number(shift, 0, 10, true)
  const failures = Array.from({ length: 6 }, (_, d) => new Set(Array.from({ length: 10 }, (_, i) => d * shift + i)))
  const joint = Array.from({ length: 100 }, (_, i) => failures.every(s => !s.has(i))).filter(Boolean).length
  return { marginal: Array(6).fill(.9), joint: joint / 100, total: 100 }
}
// Fixed historical source rows, not current service capability or replicated quality.
export const VIDEO_REPORT = Object.freeze({
  aesthetic15: Object.freeze({ mean: 3.19, rates: Object.freeze([.9693, .2178, 0]) }),
  aesthetic20: Object.freeze({ mean: 3.67, rates: Object.freeze([.9632, .6166, .092]) }),
  t2v: Object.freeze([.9755, .8497, .9632, .9375, .9330, .8393]),
  i2v: Object.freeze([.8705, .8885, .9137, .9742, .9185, .9227]),
  support: Object.freeze([20, 9, 13, 10])
})
