// Original finite teaching calculations. No model execution or measured performance.
const finite = (value, name, min, max) => {
  if (typeof value !== 'number' || !Number.isFinite(value)) throw new TypeError(`${name} must be finite`)
  if (value < min || value > max) throw new RangeError(`${name} out of range`)
  return value
}
const integer = (value, name, min, max) => {
  finite(value, name, min, max)
  if (!Number.isInteger(value)) throw new RangeError(`${name} must be an integer`)
  return value
}
const choice = (value, options) => {
  if (!options.includes(value)) throw new RangeError(`unsupported option: ${value}`)
}

export function patchOrder({ patch = 2, selected = 0, wrongOrder = false } = {}) {
  choice(patch, [1, 2, 4]); integer(selected, 'selected', 0, (4 / patch) ** 2 - 1)
  if (typeof wrongOrder !== 'boolean') throw new TypeError('wrongOrder must be boolean')
  const input = Array.from({ length: 2 }, (_, c) => Array.from({ length: 4 }, (_, y) => Array.from({ length: 4 }, (_, x) => 100 * c + 4 * y + x)))
  const restored = input.map(channel => channel.map(row => row.map(() => 0)))
  const grid = 4 / patch, vectors = []
  for (let i = 0; i < grid; i++) for (let j = 0; j < grid; j++) {
    const cuv = [], uvc = []
    for (let c = 0; c < 2; c++) for (let u = 0; u < patch; u++) for (let v = 0; v < patch; v++) cuv.push(input[c][i * patch + u][j * patch + v])
    for (let u = 0; u < patch; u++) for (let v = 0; v < patch; v++) for (let c = 0; c < 2; c++) uvc.push(input[c][i * patch + u][j * patch + v])
    for (let c = 0; c < 2; c++) for (let u = 0; u < patch; u++) for (let v = 0; v < patch; v++) {
      const k = wrongOrder ? c * patch * patch + u * patch + v : (u * patch + v) * 2 + c
      restored[c][i * patch + u][j * patch + v] = uvc[k]
    }
    vectors.push({ block: [i, j], input_cuv: cuv, output_uvc: uvc })
  }
  let mismatches = 0
  for (let c = 0; c < 2; c++) for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) if (input[c][y][x] !== restored[c][y][x]) mismatches++
  return { input, restored, selected: vectors[selected], tokens: grid * grid, raw_patch_width: 2 * patch * patch,
    mismatches, permutation_only: true, learned_projection_applied: false }
}

export function positionAttention({ position = true, permutation = 'none', focus = 1 } = {}) {
  if (typeof position !== 'boolean') throw new TypeError('position must be boolean')
  choice(permutation, ['none', 'paired', 'reassign']); finite(focus, 'focus', 0.25, 3)
  const order = permutation === 'none' ? [0, 1, 2, 3] : [2, 0, 3, 1]
  const values = [[1, 0], [0, 1], [1, 1], [-1, 0]]
  const positions = Array.from({ length: 4 }, (_, i) => [Math.sin(i % 2), Math.cos(i % 2), Math.sin(Math.floor(i / 2)), Math.cos(Math.floor(i / 2))])
  const tokens = order.map((id, slot) => Array.from({ length: 4 }, (_, d) => (id === d ? 1 : 0) + (position ? positions[permutation === 'reassign' ? slot : id][d] : 0)))
  const logits = tokens.map(q => tokens.map(k => focus * q.reduce((s, v, d) => s + v * k[d], 0) / 2))
  const weights = logits.map(row => { const max = Math.max(...row), exp = row.map(v => Math.exp(v - max)), total = exp.reduce((s, v) => s + v, 0); return exp.map(v => v / total) })
  const outputs = weights.map(row => [0, 1].map(d => row.reduce((sum, w, slot) => sum + w * values[order[slot]][d], 0)))
  const byId = Array.from({ length: 4 }, (_, id) => outputs[order.indexOf(id)])
  return { order, tokens, position_vectors: order.map((id, slot) => positions[permutation === 'reassign' ? slot : id]),
    value_vectors: order.map(id => values[id]), logits, weights, outputs, outputs_by_original_id: byId,
    query_key_width: 4, scale_divisor: 2, value_width: 2, attention_heads: 1, trained_weights: false }
}

export function modulation({ scale0 = 1, shift0 = 0.25, gate0 = 0.5, gate1 = 0, epsilon = 1e-6 } = {}) {
  finite(scale0, 'scale0', -1, 2); finite(shift0, 'shift0', -2, 2)
  for (const v of [gate0, gate1]) finite(v, 'gate', -1, 1)
  choice(epsilon, [0, 1e-6])
  const hidden = [[1, 3], [2, 6]], scales = [scale0, -0.5], shifts = [shift0, -1], gates = [gate0, gate1]
  const rows = hidden.map(h => {
    const mean = (h[0] + h[1]) / 2, variance = h.reduce((s, v) => s + (v - mean) ** 2, 0) / 2
    const normalized = h.map(v => (v - mean) / Math.sqrt(variance + epsilon))
    const modulated = normalized.map((v, i) => (1 + scales[i]) * v + shifts[i])
    return { hidden: h, mean, variance, normalized, modulated, output: h.map((v, i) => v + gates[i] * modulated[i]) }
  })
  return { rows, scales, shifts, gates, epsilon, branch: 'identity on modulated values, not a trained MLP',
    summed_output_gate_gradient: [0, 1].map(i => rows.reduce((sum, row) => sum + row.modulated[i], 0)) }
}

export function scalarGradient({ head = 0, gate = 0, rate = 0.25, steps = 3 } = {}) {
  finite(head, 'head', 0, 0.25); finite(gate, 'gate', 0, 0.25); finite(rate, 'rate', 0.05, 0.25); integer(steps, 'steps', 1, 6)
  let w = head, g = gate, a = 2
  const trace = []
  for (let step = 1; step <= steps; step++) {
    const h = 1 + g * a, y = w * h, delta = y - 1, gradients = [delta * h, delta * w * a, delta * w * g]
    const parameters = [w, g, a], next = parameters.map((v, i) => v - rate * gradients[i])
    trace.push({ step, parameters, hidden: h, prediction: y, loss: delta * delta / 2, gradients, next })
    ;[w, g, a] = next
  }
  return { trace, target: 1, input: 1, rate, simultaneous_updates: true, illustrative_scalar_steps: steps, model_runs: 0 }
}

export function modelBudget(model, base) {
  for (const row of [model, base]) for (const key of ['parameters', 'fixed', 'MACs']) integer(row[key], key, 0, 1e12)
  if (model.MACs === 0 || base.MACs === 0 || base.parameters === 0) throw new RangeError('budget denominator must be positive')
  const budget = base.MACs * 4000, steps = Math.floor(budget / model.MACs)
  return { model: model.id, parameters: model.parameters, fixed_values: model.fixed, MACs: model.MACs,
    parameter_ratio: model.parameters / base.parameters, MAC_ratio: model.MACs / base.MACs,
    fixed_updates: 4000, equal_principal_budget_updates: steps, unused_budget_per_global_sample: budget - steps * model.MACs,
    global_batch: 24, FP32_state_tensor_lower_bytes: 20 * model.parameters + 8 * model.fixed,
    actual_time: null, actual_peak_memory: null, quality: null }
}

export function cfgAndSampling({ scale = 1.5, channels = 3, entry = 'author-ddp', images = 50, world = 4, batch = 8, steps = 250 } = {}) {
  finite(scale, 'scale', 0, 5); choice(channels, [3, 4]); choice(entry, ['author-ddp', 'always-two'])
  integer(images, 'images', 1, 50000); choice(world, [1, 2, 4]); choice(batch, [8, 16]); choice(steps, [50, 250, 1000])
  const conditional = [1, -2, 3, 4], unconditional = [0, 1, 1, -2]
  const mixed = conditional.map((v, i) => i < channels ? unconditional[i] + scale * (v - unconditional[i]) : v)
  // The author entry asserts scale >= 1 before deciding whether to use CFG.
  // A rejected configuration still has an algebraic mix, but no executed sampling budget.
  const validExecution = entry !== 'author-ddp' || scale >= 1
  const branches = validExecution ? (entry === 'author-ddp' && scale === 1 ? 1 : 2) : null
  // The archived wrapper always guides the first three noise channels.
  // The four-channel algebra is available for comparison independently of the selected entry.
  const guided = !validExecution ? null : branches === 1 ? 0 : entry === 'author-ddp' ? 3 : channels
  const rounds = validExecution ? Math.ceil(images / (world * batch)) : null
  const actual = validExecution ? rounds * world * batch : null
  return { conditional, unconditional, algebraic_mix: mixed,
    valid_execution: validExecution, rejection_reason: validExecution ? null : 'Author sample_ddp requires cfg_scale >= 1 before sampling.',
    guided_channels: guided,
    effective_noise: validExecution ? conditional.map((v, i) => i < guided ? mixed[i] : v) : null,
    branches, rounds, planned_images: images, actual_images: actual, extra_images: validExecution ? actual - images : null,
    network_calls: validExecution ? rounds * world * steps : null, branch_sample_evaluations: validExecution ? actual * steps * branches : null,
    author_entry_contract: { source: 'https://github.com/facebookresearch/DiT/blob/ed81ce2229091fd4ecc9a223645f95cf379d582b/sample_ddp.py#L80-L81', minimum_cfg_scale: 1, dual_branch_condition: 'cfg_scale > 1' },
    variance_outputs_guided: false, time_grid_does_not_define_update_rule: true, generated_images: false }
}

export function teachingRecord(mode, input, result, sources) {
  return JSON.stringify({ schema: 'dit-teaching-v1', mode, input, result, sources,
    scope: 'given-array calculations or frozen shape budgets; no neural model execution',
    model_runs: 0, real_image_metrics: null, measured_speed_or_memory: null }, null, 2)
}
