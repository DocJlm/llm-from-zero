// Original teaching arithmetic. These functions do not execute an audio/model frontend.
const integer = (n, min, max, name) => {
  if (!Number.isInteger(n) || n < min || n > max) throw new RangeError(name + ' is outside this example')
  return n
}
const finiteVector = (values, name) => {
  if (!Array.isArray(values) || !values.length || !values.every(Number.isFinite)) throw new TypeError(name + ' must be finite')
}

export function frameGeometry(samples, protocol = 'whisper') {
  integer(samples, 400, 480000, 'samples')
  if (!['valid', 'center', 'whisper'].includes(protocol)) throw new RangeError('Unknown window protocol')
  const centered = protocol !== 'valid'
  const beforeDrop = centered ? Math.floor(samples / 160) + 1 : Math.floor((samples - 400) / 160) + 1
  return { samples, protocol, centered, beforeDrop, frames: beforeDrop - (protocol === 'whisper' ? 1 : 0),
    bins: 201, windowSamples: 400, hopSamples: 160, windowMs: 25, hopMs: 10 }
}

export function windowBounds(index, centered = true) {
  integer(index, 0, 3000, 'window index')
  const start = 160 * index - (centered ? 200 : 0)
  return { index, start, stop: start + 400, center: start + 200 }
}

export function windowValid(index, samples, policy) {
  integer(samples, 1, 480000, 'valid samples')
  const b = windowBounds(index)
  if (policy === 'center') return b.center >= 0 && b.center < samples
  if (policy === 'whole_window') return b.start >= 0 && b.stop <= samples
  if (policy === 'overlap') return b.stop > 0 && b.start < samples
  throw new RangeError('Unknown support policy')
}

export function maskGeometry(samples) {
  integer(samples, 1, 480000, 'valid samples')
  const masks = Object.fromEntries(['center', 'whole_window', 'overlap'].map(policy =>
    [policy, Array.from({ length: 3000 }, (_, i) => windowValid(i, samples, policy))]))
  const counts = Object.fromEntries(Object.entries(masks).map(([key, values]) => [key, values.filter(Boolean).length]))
  let allCenter = 0, allWhole = 0, anyCenter = 0
  for (let j = 0; j < 1500; j++) {
    const possible = Array.from({ length: 5 }, (_, k) => 2 * j - 2 + k)
    const inside = possible.filter(i => i >= 0 && i < 3000)
    if (inside.length === 5 && inside.every(i => masks.center[i])) allCenter++
    if (inside.length === 5 && inside.every(i => masks.whole_window[i])) allWhole++
    if (inside.some(i => masks.center[i])) anyCenter++
  }
  return { samples, totalFrames: 3000, counts,
    convolutionGeometry: { totalPositions: 1500, prefixLength: Math.ceil(counts.center / 2), allCenter, allWhole, anyCenter } }
}

export function toyMel(powers) {
  finiteVector(powers, 'powers')
  if (powers.length !== 4 || powers.some(p => p < 0)) throw new RangeError('Four nonnegative powers required')
  const projected = [(powers[0] + powers[1]) / 2, (powers[2] + powers[3]) / 2]
  const floored = projected.map(p => Math.max(p, 1e-10))
  const logs = floored.map(Math.log10)
  const relativeFloor = Math.max(...logs) - 8
  const clipped = logs.map(v => Math.max(v, relativeFloor))
  return { powers: [...powers], projected, floored, logs, relativeFloor, clipped,
    normalized: clipped.map(v => (v + 4) / 4) }
}

export function residualQuantize(target, books, layers) {
  finiteVector(target, 'target')
  integer(layers, 1, books.length, 'layers')
  let residual = [...target], reconstruction = target.map(() => 0)
  const steps = []
  for (const book of books.slice(0, layers)) {
    if (!Array.isArray(book) || !book.length) throw new RangeError('Empty codebook')
    let selected = 0, best = Infinity
    const distances = book.map((row, i) => {
      finiteVector(row, 'code vector')
      if (row.length !== target.length) throw new RangeError('Code dimension mismatch')
      const d = row.reduce((sum, value, j) => sum + (residual[j] - value) ** 2, 0)
      if (d < best) { selected = i; best = d }
      return d
    })
    const vector = book[selected]
    reconstruction = reconstruction.map((v, i) => v + vector[i])
    residual = residual.map((v, i) => v - vector[i])
    steps.push({ index: selected, selected: [...vector], candidate_squared_distances: distances,
      reconstruction: [...reconstruction], residual: [...residual],
      squared_error: residual.reduce((sum, v) => sum + v * v, 0) })
  }
  return { target: [...target], layers, indices: steps.map(s => s.index), steps,
    reconstruction, residual, squaredError: steps.at(-1).squared_error }
}

export function fixedWidthRate(frameRate, codebooks, bins = 1024) {
  integer(frameRate, 1, 100000, 'frame rate')
  integer(codebooks, 1, 1024, 'codebooks')
  integer(bins, 2, 1048576, 'bins')
  const bitsPerIndex = Math.ceil(Math.log2(bins))
  const indicesPerSecond = frameRate * codebooks
  return { frameRate, codebooks, bins, bitsPerIndex, indicesPerSecond,
    bitsPerSecond: indicesPerSecond * bitsPerIndex,
    oneSecondPayloadBytes: Math.ceil(indicesPerSecond * bitsPerIndex / 8) }
}

export function authoredAttention({ keyMask = true, zeroQuery = false, validDenominator = false } = {}) {
  if (![keyMask, zeroQuery, validDenominator].every(v => typeof v === 'boolean')) throw new TypeError('Boolean policies required')
  const keys = [1, 2, 0, 0], values = [10, 20, 0, 0]
  const weights = [1, 0].map(query => {
    const scores = keys.map((k, i) => keyMask && i >= 2 ? -Infinity : query * k)
    const max = Math.max(...scores)
    const unnormalized = scores.map(s => Math.exp(s - max))
    const total = unnormalized.reduce((a, b) => a + b, 0)
    return unnormalized.map(w => w / total)
  })
  const outputs = weights.map(row => row.reduce((sum, w, i) => sum + w * values[i], 0))
  const usedOutputs = [outputs[0], zeroQuery ? 0 : outputs[1]]
  const pooled = validDenominator ? usedOutputs[0] : (usedOutputs[0] + usedOutputs[1]) / 2
  return { keyMask, zeroQuery, validDenominator, weights, outputs, usedOutputs,
    denominator: validDenominator ? 1 : 2, pooled }
}
