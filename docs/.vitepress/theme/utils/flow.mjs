// Original bounded teaching calculations. No learned model or benchmark execution.
const finite = (x, lo, hi) => {
  if (typeof x !== 'number' || !Number.isFinite(x) || x < lo || x > hi) throw new RangeError('finite input outside teaching range')
  return x
}
const integer = (x, lo, hi) => { finite(x, lo, hi); if (!Number.isInteger(x)) throw new RangeError('integer required'); return x }
const choice = (x, values) => { if (!values.includes(x)) throw new RangeError('unsupported choice'); return x }
const add = (x, y, h = 1) => x.map((v, i) => v + h * y[i])
const sub = (x, y) => x.map((v, i) => v - y[i])
const norm = a => Math.hypot(...a)
const sum = a => a.reduce((s, v) => s + v, 0)
export const NOISE = Object.freeze([2, -1, 0, 3])
export const DATA = Object.freeze([0, 3, 2, -1])

export function schedule(path, t) {
  choice(path, ['linear', 'cosine']); finite(t, 0, 1)
  if (path === 'linear') return { alpha: t, sigma: 1 - t, da: 1, ds: -1 }
  const alpha = t === 0 ? 0 : t === 1 ? 1 : Math.sin(Math.PI * t / 2)
  const sigma = t === 0 ? 1 : t === 1 ? 0 : Math.cos(Math.PI * t / 2)
  return { alpha, sigma, da: Math.PI * sigma / 2, ds: -Math.PI * alpha / 2 }
}

export function pathExample({ path = 'linear', clock = 'forward', s = .25, h = .1 } = {}) {
  choice(clock, ['forward', 'reverse', 'square']); finite(s, 0, 1); finite(h, 0, .25)
  const time = z => clock === 'reverse' ? 1 - z : clock === 'square' ? z * z : z
  const rate = clock === 'reverse' ? -1 : clock === 'square' ? 2 * s : 1
  const at = z => { const q = schedule(path, time(z)); return NOISE.map((n, i) => q.alpha * DATA[i] + q.sigma * n) }
  const q = schedule(path, time(s)), current = at(s), actualH = Math.min(h, 1 - s)
  const physicalVelocity = NOISE.map((n, i) => q.da * DATA[i] + q.ds * n)
  const velocity = physicalVelocity.map(v => v * rate), euler = add(current, velocity, actualH), exactNext = at(s + actualH)
  return { path, clock, s, requested_h: h, actual_h: actualH, t: time(s), dt_ds: rate,
    current, physical_velocity: physicalVelocity, clock_velocity: velocity, euler_next: euler, exact_next: exactNext,
    local_error: norm(sub(euler, exactNext)), path_points: Array.from({ length: 65 }, (_, i) => at(i / 64)),
    given_endpoints: true, learned_marginal_field: false }
}

export function conditionalAverage({ p = .75, prediction = 0 } = {}) {
  finite(p, 0, 1); finite(prediction, -4, 4)
  const mean = 4 * p - 2, variance = 16 * p * (1 - p)
  const loss = p * (prediction - 2) ** 2 + (1 - p) * (prediction + 2) ** 2
  return { labels: [-2, 2], probabilities: [1 - p, p], conditional_mean: mean, prediction,
    irreducible_loss: variance, excess_loss: (prediction - mean) ** 2, expected_loss: loss,
    expected_prediction_gradient: 2 * (prediction - mean), scope: 'regression at one given identical input, not a complete discrete flow' }
}

export function parameterization({ path = 'linear', t = .25, output = 'noise', residual = .5 } = {}) {
  const q = schedule(path, t); choice(output, ['noise', 'data', 'velocity']); finite(residual, -1, 1)
  const noise = -1, data = 3, x = q.alpha * data + q.sigma * noise, velocity = q.da * data + q.ds * noise
  const truth = output === 'noise' ? noise : output === 'data' ? data : velocity
  const native = truth + residual
  const singular = (output === 'noise' && q.alpha === 0) || (output === 'data' && q.sigma === 0)
  const coefficient = singular ? null : output === 'noise' ? q.ds - q.da * q.sigma / q.alpha : output === 'data' ? q.da - q.ds * q.alpha / q.sigma : 1
  const converted = singular ? null : output === 'noise' ? q.da / q.alpha * x + coefficient * native : output === 'data' ? q.ds / q.sigma * x + coefficient * native : native
  return { path, t, output, noise, data, x, true_velocity: velocity, native_truth: truth, native_prediction: native, native_error: residual,
    valid: !singular, reason: singular ? (output === 'noise' ? 'alpha=0，不能由该公式恢复速度' : 'sigma=0，不能由该公式恢复速度') : null,
    converted_velocity: converted, conversion_coefficient: coefficient, squared_error_weight: singular ? null : coefficient ** 2,
    native_squared_error: residual ** 2, velocity_squared_error: singular ? null : (converted - velocity) ** 2,
    weighted_native_error: singular ? null : coefficient ** 2 * residual ** 2, ...q }
}

export function gaussianSolve({ method = 'euler', nfe = 16, bias = 0 } = {}) {
  choice(method, ['euler', 'midpoint', 'rk4']); integer(nfe, 1, 128); finite(bias, -.5, .5)
  const stages = { euler: 1, midpoint: 2, rk4: 4 }[method]
  if (nfe % stages) throw new RangeError('NFE must match method stage count')
  const steps = nfe / stages, h = 1 / steps, mean = [2, -1], start = [1, 1]
  let calls = 0, x = [...start]
  const field = (t, z) => {
    calls++
    const s = (1 - t) ** 2 + t * t
    return z.map((v, i) => mean[i] + (2 * t - 1) / s * (v - t * mean[i]) + (i === 0 ? bias : 0))
  }
  const exact = (t, b) => {
    const root = Math.sqrt((1 - t) ** 2 + t * t)
    const offset = b * root / Math.SQRT2 * (Math.asinh(2 * t - 1) + Math.asinh(1))
    return start.map((v, i) => t * mean[i] + root * v + (i === 0 ? offset : 0))
  }
  const trace = [{ t: 0, point: [...x] }]
  for (let i = 0; i < steps; i++) {
    const t = i / steps, k1 = field(t, x)
    if (method === 'euler') x = add(x, k1, h)
    else if (method === 'midpoint') x = add(x, field(t + h / 2, add(x, k1, h / 2)), h)
    else {
      const k2 = field(t + h / 3, add(x, k1, h / 3))
      const k3 = field(t + 2 * h / 3, add(x, k1.map((a, j) => -a / 3 + k2[j]), h))
      const k4 = field((i + 1) / steps, add(x, k1.map((a, j) => a - k2[j] + k3[j]), h))
      x = add(x, k1.map((a, j) => (a + 3 * k2[j] + 3 * k3[j] + k4[j]) / 8), h)
    }
    trace.push({ t: (i + 1) / steps, point: [...x] })
  }
  const truth = exact(1, 0), used = exact(1, bias), solverError = sub(x, used), fieldError = sub(used, truth)
  return { method, variant: method === 'rk4' ? '3/8 rule' : method, nfe: calls, steps, bias, start, mean, endpoint: x,
    true_endpoint: truth, used_field_exact_endpoint: used, solver_error_vector: solverError, field_error_vector: fieldError,
    total_error_vector: sub(x, truth), solver_error: norm(solverError), field_error: norm(fieldError), total_error: norm(sub(x, truth)), trace,
    exact_paths: Array.from({ length: 65 }, (_, i) => ({ t: i / 64, original: exact(i / 64, 0), used: exact(i / 64, bias) })) }
}

export function solverBudget({ nfe = 16, bias = 0 } = {}) {
  integer(nfe, 4, 128); if (nfe % 4) throw new RangeError('shared NFE must be a multiple of four')
  const rows = ['euler', 'midpoint', 'rk4'].map(method => gaussianSolve({ method, nfe, bias }))
  return { per_method_nfe: nfe, total_field_calls: sum(rows.map(r => r.nfe)), bias, rows, model_runs: 0 }
}

function permutations(a) { return a.length === 0 ? [[]] : a.flatMap((v, i) => permutations(a.filter((_, j) => j !== i)).map(rest => [v, ...rest])) }
export function couplingExample({ kind = 'fixed', t = .5, bias = .5 } = {}) {
  choice(kind, ['fixed', 'optimal', 'teacher']); finite(t, 0, 1); finite(bias, -.5, .5)
  const source = [[-1, -1], [1, -1], [-1, 1], [1, 1]]
  const data = source.map(p => add(p, [3, 0])), teacher = source.map(p => add(p, [3 + bias, 0]))
  const cost = (target, perm) => sum(source.map((p, i) => sum(sub(target[perm[i]], p).map(v => v * v))))
  const ordered = permutations([0, 1, 2, 3]).map(perm => ({ perm, cost: cost(data, perm) })).sort((a, b) => a.cost - b.cost)
  const target = kind === 'teacher' ? teacher : data, perm = kind === 'fixed' ? [3, 2, 1, 0] : kind === 'optimal' ? ordered[0].perm : [0, 1, 2, 3]
  const velocities = source.map((p, i) => sub(target[perm[i]], p))
  return { kind, t, bias, source, desired_target: data, paired_target: target, permutation: perm,
    velocities, current: source.map((p, i) => add(p, velocities[i], t)), total_squared_cost: cost(target, perm),
    desired_batch_optimal_cost: ordered[0].cost, endpoint_mean_error: kind === 'teacher' ? Math.abs(bias) : 0,
    conditional_acceleration: 0, exhaustive_pairings: 24, learned_marginal_trajectory: false }
}

export function denominatorExample({ world = 4, valid = 53, micro = 8, returned = 24, success = 20 } = {}) {
  choice(world, [1, 2, 4, 8]); integer(valid, 1, 64); choice(micro, [4, 8, 16]); integer(returned, 0, 32); integer(success, 0, returned)
  const accumulation = Math.ceil(valid / (world * micro)), slots = world * micro * accumulation
  const samples = Array.from({ length: valid }, (_, i) => {
    const weight = i % 2 ? 4 : 1, label = i % 3 - 1
    return { id: i, rank: i % world, weight, label, gradient_numerator: 2 * weight * (1 - label) }
  })
  const rows = Array.from({ length: world }, (_, rank) => {
    const local = samples.filter(v => v.rank === rank), numerator = sum(local.map(v => v.gradient_numerator))
    return { rank, count: local.length, numerator, scaled_local_gradient: world / valid * numerator }
  })
  const numerator = sum(samples.map(v => v.gradient_numerator)), weightSum = sum(samples.map(v => v.weight))
  return { world, valid, micro, accumulation, slots, masked_slots: slots - valid, samples, ranks: rows,
    global_gradient: numerator / valid, averaged_rank_gradient: sum(rows.map(r => r.scaled_local_gradient)) / world,
    weight_sum: weightSum, incorrectly_weight_normalized_gradient: numerator / weightSum,
    sample_plan: 32, returned, success, failed_or_missing: 32 - returned,
    planned_success_rate: success / 32, returned_success_rate: returned === 0 ? null : success / returned,
    DDP_executed: false, model_runs: 0, toy_definition: 'scalar prediction theta=1; y_i=i%3-1; w_i=1,4 alternating; ID i assigned cyclically to rank i%W' }
}

export function plotProjection(paths, extras = []) {
  const points = [...paths.flat(), ...extras]
  if (!points.length || points.some(p => p.length < 2 || !p.slice(0, 2).every(Number.isFinite))) throw new RangeError('finite 2D points required')
  const xs = points.map(p => p[0]), ys = points.map(p => p[1])
  const xmin = Math.min(...xs) - .35, xmax = Math.max(...xs) + .35, ymin = Math.min(...ys) - .35, ymax = Math.max(...ys) + .35
  const project = p => [52 + (p[0] - xmin) / (xmax - xmin) * 406, 218 - (p[1] - ymin) / (ymax - ymin) * 184]
  return { bounds: { xmin, xmax, ymin, ymax }, project, polylines: paths.map(a => a.map(p => project(p).join(',')).join(' ')) }
}

export function teachingRecord(mode, inputs, result, sources) {
  return JSON.stringify({ version: 'flow-interactions-v1', mode, scope: 'original bounded calculations; no model training, generated images, or hardware measurements',
    inputs, result, sources, model_runs: 0, optimizer_updates: 0 }, null, 2)
}
