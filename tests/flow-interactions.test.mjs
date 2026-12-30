import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { readInput, skippedInputs } from './support/sparse-inputs.mjs'
import crypto from 'node:crypto'
import { schedule, pathExample, conditionalAverage, parameterization, gaussianSolve, solverBudget, couplingExample, denominatorExample, plotProjection, teachingRecord } from '../docs/.vitepress/theme/utils/flow.mjs'

const close = (a, b, eps = 1e-11) => assert.ok(Math.abs(a - b) <= eps * Math.max(1, Math.abs(b)), `${a} != ${b}`)
const vector = (a, b, eps) => { assert.equal(a.length, b.length); a.forEach((v, i) => close(v, b[i], eps)) }
const saved = JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/flow-examples.json', 'utf8'))
const sparse = skippedInputs(saved.sources.map(row => row.path), () => true)

test('saved comparison identities remain original, without rerunning producer scripts', () => {
  assert.equal(saved.sources.length, 5)
  for (const r of saved.sources) {
    const b = readInput(r.path, sparse); assert.equal(b.length, r.bytes)
    assert.equal(crypto.createHash('sha256').update(b).digest('hex'), r.sha256)
  }
})

test('clock chain rule, reverse signs, square-clock rational example and endpoint stop', () => {
  const a = pathExample(); vector(a.current, [1.5, 0, .5, 2]); vector(a.clock_velocity, [-2, 4, 2, -4])
  vector(a.euler_next, [1.3, .4, .7, 1.6]); close(a.local_error, 0)
  const rev = pathExample({ clock: 'reverse', s: .75 }); vector(rev.current, a.current); vector(rev.clock_velocity, [2, -4, -2, 4])
  const square = pathExample({ clock: 'square' }); vector(square.current.slice(0, 2), [15 / 8, -3 / 4])
  vector(square.euler_next.slice(0, 2), [71 / 40, -11 / 20]); vector(square.exact_next.slice(0, 2), [351 / 200, -51 / 100])
  for (const path of ['linear', 'cosine']) for (const clock of ['forward', 'reverse', 'square']) {
    const s = .37, step = 1e-6, mid = pathExample({ path, clock, s })
    const left = pathExample({ path, clock, s: s - step }), right = pathExample({ path, clock, s: s + step })
    vector(mid.clock_velocity, right.current.map((v, i) => (v - left.current[i]) / (2 * step)), 1e-9)
    const end = pathExample({ path, clock, s: 1 }); assert.equal(end.actual_h, 0); vector(end.euler_next, end.current)
    close(pathExample({ path, clock, s: .99, h: .1 }).actual_h, .01)
  }
})

test('conditional regression loss decomposes and best loss need not be zero', () => {
  const a = conditionalAverage(); assert.equal(a.conditional_mean, 1); assert.equal(a.irreducible_loss, 3); assert.equal(a.expected_loss, 4)
  assert.equal(conditionalAverage({ p: .75, prediction: 1 }).expected_loss, 3)
  for (let k = 0; k <= 20; k++) for (const prediction of [-4, -2, 0, 1, 2, 4]) {
    const p = k / 20, r = conditionalAverage({ p, prediction })
    close(r.expected_loss, r.irreducible_loss + r.excess_loss)
    assert.ok(r.excess_loss >= 0 && r.irreducible_loss >= 0)
    const atMean = conditionalAverage({ p, prediction: r.conditional_mean }); close(atMean.expected_prediction_gradient, 0)
  }
})

test('parameter conversion matches scalar worked values and retains singular endpoints', () => {
  const eps = parameterization(); assert.equal(eps.x, 0); assert.equal(eps.true_velocity, 4); assert.equal(eps.converted_velocity, 2)
  assert.equal(eps.squared_error_weight, 16); assert.equal(eps.velocity_squared_error, 4)
  const data = parameterization({ output: 'data' }); close(data.converted_velocity, 14 / 3); close(data.velocity_squared_error, 4 / 9)
  for (const path of ['linear', 'cosine']) for (const output of ['noise', 'data', 'velocity']) for (let k = 0; k <= 100; k++) {
    const r = parameterization({ path, t: k / 100, output, residual: -.35 })
    if ((k === 0 && output === 'noise') || (k === 100 && output === 'data')) {
      assert.equal(r.valid, false); assert.equal(r.converted_velocity, null); assert.equal(r.squared_error_weight, null)
    } else { assert.equal(r.valid, true); close(r.velocity_squared_error, r.weighted_native_error, 1e-9) }
  }
  assert.equal(parameterization({ t: 0, residual: 0 }).valid, false)
  assert.equal(schedule('cosine', 0).alpha, 0); assert.equal(schedule('cosine', 1).sigma, 0)
})

test('pairing costs attain a mean-displacement lower bound, while teacher bias remains', () => {
  const fixed = couplingExample(); assert.equal(fixed.total_squared_cost, 68)
  const optimal = couplingExample({ kind: 'optimal' }); assert.equal(optimal.total_squared_cost, 4 * 3 ** 2)
  assert.deepEqual(optimal.permutation, [0, 1, 2, 3]); assert.equal(optimal.exhaustive_pairings, 24)
  const teacher = couplingExample({ kind: 'teacher' }); assert.equal(teacher.total_squared_cost, 49); assert.equal(teacher.endpoint_mean_error, .5)
  for (const kind of ['fixed', 'optimal', 'teacher']) {
    const start = couplingExample({ kind, t: 0 }), end = couplingExample({ kind, t: 1 }), mid = couplingExample({ kind, t: .5 })
    start.current.forEach((p, i) => vector(p, start.source[i]))
    mid.current.forEach((p, i) => vector(p, start.source[i].map((v, j) => (v + end.current[i][j]) / 2)))
    assert.equal(mid.conditional_acceleration, 0); assert.equal(mid.learned_marginal_trajectory, false)
  }
})

test('solver equations reproduce frozen Python outputs and a separate midpoint coincidence', () => {
  const report = JSON.parse(readInput('labs/111-flow-matching/results/reader-interface-v1/report.json', sparse))
  const rows = report.checks.find(r => r.name === 'same_NFE_different_steps_known_exact_endpoint').evidence.result.methods
  const browser = solverBudget(); assert.equal(browser.total_field_calls, 48)
  browser.rows.forEach((r, i) => { vector(r.endpoint, rows[i].numerical_endpoint); close(r.solver_error, rows[i].solver_error_L2); assert.equal(r.nfe, 16) })
  vector(gaussianSolve({ nfe: 1 }).endpoint, [2, -1])
  vector(gaussianSolve({ method: 'midpoint', nfe: 2 }).endpoint, [3, 0])
  vector(gaussianSolve({ method: 'midpoint', nfe: 2, bias: .2 }).endpoint, [3.2, 0])
  assert.ok(gaussianSolve({ method: 'midpoint', nfe: 2, bias: .2 }).solver_error > .049)
})

test('all offered NFE/bias settings count real calls and separate vector errors', () => {
  for (const nfe of [4, 8, 16, 32, 64, 128]) for (const bias of [-.5, 0, .2, .5]) {
    const result = solverBudget({ nfe, bias }); assert.equal(result.total_field_calls, 3 * nfe)
    for (const r of result.rows) {
      assert.equal(r.nfe, nfe); vector(r.total_error_vector, r.solver_error_vector.map((v, i) => v + r.field_error_vector[i]))
      close(r.field_error, Math.abs(bias * Math.SQRT2 * Math.asinh(1)))
      vector(r.exact_paths[0].used, [1, 1]); vector(r.exact_paths.at(-1).used, r.used_field_exact_endpoint)
      assert.ok(r.endpoint.every(Number.isFinite))
    }
  }
  const high = gaussianSolve({ method: 'rk4', nfe: 64, bias: .2 }); assert.ok(high.solver_error < 3e-7); assert.ok(high.total_error > .249)
})

test('rank weighted sums preserve a finite-difference gradient including empty ranks', () => {
  const three = denominatorExample({ valid: 3, world: 4 }); assert.equal(three.global_gradient, 4); assert.equal(three.incorrectly_weight_normalized_gradient, 2)
  for (const valid of [1, 3, 53, 64]) for (const world of [1, 2, 4, 8]) for (const micro of [4, 8, 16]) {
    const r = denominatorExample({ valid, world, micro })
    close(r.global_gradient, r.averaged_rank_gradient)
    const loss = theta => r.samples.reduce((s, item) => s + item.weight * (theta - item.label) ** 2, 0) / valid
    close(r.global_gradient, (loss(1 + 1e-5) - loss(1 - 1e-5)) / 2e-5, 1e-9)
    assert.equal(r.ranks.reduce((n, row) => n + row.count, 0), valid)
    assert.equal(r.slots, valid + r.masked_slots); assert.equal(r.DDP_executed, false)
  }
  const d = denominatorExample(); assert.equal(d.slots, 64); assert.equal(d.masked_slots, 11)
  const empty = denominatorExample({ returned: 0, success: 0 }); assert.equal(empty.returned_success_rate, null); assert.equal(empty.planned_success_rate, 0)
})

test('plots contain projected points and records retain complete finite inputs and scope', () => {
  const result = pathExample({ path: 'cosine', clock: 'square', s: .9 }), points = [...result.path_points, result.euler_next, result.exact_next]
  const plot = plotProjection([result.path_points], points)
  points.forEach(p => { const [x, y] = plot.project(p); assert.ok(x > 52 && x < 458 && y > 34 && y < 218) })
  const record = JSON.parse(teachingRecord('path', { path: 'cosine', clock: 'square', s: .9 }, result, saved.sources))
  assert.equal(record.model_runs, 0); assert.equal(record.optimizer_updates, 0); assert.deepEqual(record.result, result)
  assert.equal(record.sources.length, 5)
})

test('invalid numeric, method, endpoint, and count inputs are rejected', () => {
  for (const fn of [() => pathExample({ s: NaN }), () => pathExample({ h: -.1 }), () => pathExample({ clock: 'other' }),
    () => conditionalAverage({ p: 1.1 }), () => parameterization({ t: -1 }), () => parameterization({ output: 'score' }),
    () => gaussianSolve({ nfe: 3, method: 'midpoint' }), () => solverBudget({ nfe: 6 }), () => solverBudget({ bias: Infinity }),
    () => couplingExample({ kind: 'unknown' }), () => denominatorExample({ world: 3 }), () => denominatorExample({ valid: 0 }),
    () => denominatorExample({ returned: 1, success: 2 }), () => plotProjection([[[NaN, 0]]])]) assert.throws(fn, RangeError)
})
