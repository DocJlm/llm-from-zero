// Finite author examples for the reader. These functions do not run audio models.
const sum = values => values.reduce((a, b) => a + b, 0)
const mean = values => values.length ? sum(values) / values.length : null
function integer(value, min, max, name) {
  if (!Number.isInteger(value) || value < min || value > max) throw new RangeError(name)
}
function finite(value, name) {
  if (!Number.isFinite(value)) throw new TypeError(name)
}

export function conditionalMean(weightA) {
  finite(weightA, 'weightA')
  if (weightA < 0 || weightA > 1) throw new RangeError('weightA')
  const x = 2 * weightA - 1
  return {
    weights: [weightA, 1 - weightA], prediction: [x, -x],
    meanMSE: 4 * weightA * (1 - weightA),
    fixedAMSE: 4 * (1 - weightA), fixedBMSE: 4 * weightA,
    independentDrawMSE: 8 * weightA * (1 - weightA), knownConditionMSE: 0,
  }
}

export function recurrenceExample(increment, target = [1, 2, 3], initial = 0) {
  finite(increment, 'increment')
  finite(initial, 'initial')
  const teacher = [], free = []
  let previous = initial
  for (let i = 0; i < target.length; i++) {
    finite(target[i], 'target')
    const reference = i === 0 ? initial : target[i - 1]
    teacher.push({ input: reference, output: reference + increment, target: target[i] })
    free.push({ input: previous, output: previous + increment, target: target[i] })
    previous += increment
  }
  const mse = rows => mean(rows.map(r => (r.output - r.target) ** 2))
  return { teacher, free, teacherMSE: mse(teacher), freeMSE: mse(free) }
}

export function stopDecision(probabilities, threshold = 0.5) {
  finite(threshold, 'threshold')
  for (const p of probabilities) {
    finite(p, 'probability')
    if (p < 0 || p > 1) throw new RangeError('probability')
  }
  const index = probabilities.findIndex(p => p > threshold)
  return { index: index < 0 ? null : index, consumed: index < 0 ? probabilities.length : index + 1,
    status: index < 0 ? 'truncated' : 'complete', comparison: 'strict_greater_than' }
}

export function expandDurations(features, durations) {
  if (!features.length || features.length !== durations.length) throw new RangeError('features/durations')
  const width = features[0].length
  if (!width || features.some(row => row.length !== width)) throw new RangeError('feature width')
  for (const row of features) for (const x of row) finite(x, 'feature')
  durations.forEach(d => integer(d, 0, 64, 'duration'))
  const frames = sum(durations)
  if (frames > 64) throw new RangeError('frame budget')
  const ids = [], intervals = []
  let position = 0
  durations.forEach((d, i) => {
    intervals.push([position, position + d])
    ids.push(...Array(d).fill(i))
    position += d
  })
  const expanded = ids.map(i => [...features[i]])
  const numerator = sum(expanded.flat().map(x => x * x)), denominator = frames * width
  return { frames, ids, intervals, expanded,
    repeat: ids.map(i => features.map((_, j) => Number(i === j))),
    numerator, denominator, loss: denominator ? numerator / denominator : null,
    gradient: denominator ? features.map((row, i) => row.map(x => 2 * durations[i] * x / denominator)) : null }
}

export function durationBatch(samples, storageFrames = 8) {
  integer(storageFrames, 0, 64, 'storageFrames')
  const storage = Math.max(storageFrames, ...samples.map(s => s.frames))
  const valid = samples.filter(s => s.denominator > 0)
  const numerator = sum(samples.map(s => s.numerator))
  const denominator = sum(samples.map(s => s.denominator))
  // The teaching samples all have two feature coordinates, including empty samples.
  const storedElements = samples.length * storage * 2
  return { storageFrames: storage, numerator, denominator, storedElements,
    pooled: denominator ? numerator / denominator : null,
    macro: mean(valid.map(s => s.loss)), includedSamples: valid.length,
    excludedEmpty: samples.length - valid.length,
    wrongStorageMean: storedElements ? numerator / storedElements : null }
}

export function codecPlan(table, delays, completedRows, target = [1, 1], frameMs = 80) {
  const T = table.length, K = delays.length
  if (!K || table.some(row => row.length !== K)) throw new RangeError('codec shape')
  delays.forEach(d => integer(d, 0, 8, 'delay'))
  const rows = T ? T + Math.max(...delays) : 0
  integer(completedRows, 0, rows, 'completedRows')
  if (T) { integer(target[0], 0, T - 1, 'target frame'); integer(target[1], 0, K - 1, 'target codebook') }
  const grid = Array.from({ length: rows }, () => Array(K).fill(null))
  const all = []
  table.forEach((values, t) => values.forEach((value, q) => {
    integer(value, 0, 2047, 'codec id')
    const s = t + delays[q], cell = { value, t, q, s, order: s * K + q }
    grid[s][q] = cell
    all.push(cell)
  }))
  all.sort((a, b) => a.order - b.order)
  const chosen = T ? all.find(c => c.t === target[0] && c.q === target[1]) : null
  const history = chosen ? all.filter(c => c.order < chosen.order).map(c => [c.t, c.q]) : []
  const missing = all.filter(c => c.s >= completedRows).sort((a, b) => a.t - b.t || a.q - b.q).map(c => [c.t, c.q])
  const completeFrames = table.map((values, t) => ({ t, values: [...values], readyRow: t + Math.max(...delays) }))
    .filter(frame => frame.readyRow < completedRows)
  return { grid, rows, valid: T * K, stored: rows * K, completedRows, target: chosen,
    history, missing, completeFrames,
    readyMs: table.map((_, t) => (t + Math.max(...delays) + 1) * frameMs) }
}

export function playbackAt(scenario, timeMs) {
  finite(timeMs, 'timeMs')
  return scenario.actual.map(result => {
    const milliseconds = sum(result.content_spans_ms.map(([start, end]) => Math.max(0, Math.min(timeMs, end) - start)))
    return { generation: result.generation, playedSamples: Math.round(milliseconds * scenario.config.sample_rate / 1000) }
  })
}

export function cancellationParts(scenario) {
  const old = scenario.actual.find(r => r.status === 'cancelled')
  if (!old) return null
  const planned = scenario.coverage.find(r => r.generation === old.generation).planned_samples
  return { generation: old.generation, cancelledAt: old.cancelled_at_ms, planned,
    before: old.played_before_cancel_samples, residual: old.residual_after_cancel_samples,
    discarded: old.discarded_application_samples, notAccepted: planned - old.accepted_samples,
    staleEvents: old.stale_events }
}

export function ratingSummary(plan, ratings) {
  const byId = new Map(plan.map(slot => [slot.slot_id, slot]))
  if (byId.size !== plan.length) throw new RangeError('duplicate rating slot')
  const seen = new Set(), systems = [...new Set(plan.map(p => p.system))], pairs = new Map()
  const rows = ratings.map(r => {
    const slot = byId.get(r.slot_id)
    if (!slot || seen.has(r.slot_id)) throw new RangeError('unknown/duplicate rating')
    integer(r.score, 1, 5, 'rating')
    seen.add(r.slot_id)
    const key = JSON.stringify([slot.material_id, slot.listener_id, slot.question_id, slot.attempt])
    if (!pairs.has(key)) pairs.set(key, {})
    pairs.get(key)[slot.system] = r.score
    return { ...slot, score: r.score }
  })
  const results = Object.fromEntries(systems.map(system => {
    const values = rows.filter(r => r.system === system), materials = [...new Set(values.map(r => r.material_id))]
    const itemMeans = materials.map(id => mean(values.filter(r => r.material_id === id).map(r => r.score)))
    const planned = plan.filter(p => p.system === system).length, missing = planned - values.length
    const total = sum(values.map(r => r.score))
    return [system, { observed: values.length, planned, missing, row: mean(values.map(r => r.score)),
      item: mean(itemMeans), materials: materials.length,
      bounds: planned ? [(total + missing) / planned, (total + 5 * missing) / planned] : null }]
  }))
  const differences = [...pairs.values()].filter(p => p.A !== undefined && p.B !== undefined).map(p => p.B - p.A)
  return { rows, systems: results, pairedDifferences: differences, pairedMean: mean(differences),
    differenceBounds: results.A?.bounds && results.B?.bounds
      ? [results.B.bounds[0] - results.A.bounds[1], results.B.bounds[1] - results.A.bounds[0]] : null }
}

export function rankObjective(counts) {
  counts.forEach(n => integer(n, 0, 64, 'count'))
  if (counts.length !== 2) throw new RangeError('two ranks')
  const sums = counts.map((n, i) => n * (i === 0 ? 2 : 4)), total = sum(counts)
  return { counts: [...counts], sums, total,
    localMeans: sums.map((s, i) => counts[i] ? s / counts[i] : null),
    naiveRankMean: counts.every(n => n > 0) ? 3 : null,
    pooled: total ? sum(sums) / total : null,
    backwardScalars: total ? sums.map(s => 2 * s / total) : null,
    skipUpdate: total === 0 }
}

function rounded(value) {
  if (typeof value === 'number') {
    if (!Number.isFinite(value)) throw new TypeError('nonfinite computed record')
    return Number(value.toPrecision(14))
  }
  if (Array.isArray(value)) return value.map(rounded)
  if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, rounded(v)]))
  return value
}

export function recordJson(computedRecord, savedRecord = null) {
  return JSON.stringify({ kind: 'author_teaching_record', computed: rounded(computedRecord), saved: savedRecord }, null, 2)
}
