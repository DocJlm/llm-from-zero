import test from 'node:test'
import assert from 'node:assert/strict'
import { readInput, skippedInputs } from './support/sparse-inputs.mjs'
import { causalVideoBudget, pipelineCost, timelineEvidence, ratingDistribution, jointBounds, originalOverlap, VIDEO_REPORT } from '../docs/.vitepress/theme/utils/seed-video.mjs'

test('causal first-frame scalar accounting across 257 legal lengths', () => {
  for (let n = 0; n <= 256; n++) {
    const r = causalVideoBudget(4 * n + 1, 720, 1280)
    assert.equal(r.latentFrames, n + 1)
    assert.equal(r.tokens, (n + 1) * 3600)
    assert.ok(Math.abs(r.scalarRatio - (1 / 64 + 3 / (64 * (4 * n + 1)))) < 1e-12)
  }
  assert.equal(causalVideoBudget(1, 256, 256).inverseRatio, 16)
  assert.equal(causalVideoBudget(5, 256, 256).inverseRatio, 40)
  for (const args of [[4, 720, 1280], [121, 1080, 1920], [0, 256, 256], [1, 16, 16, 0]]) assert.throws(() => causalVideoBudget(...args))
})
test('component speedups leave fixed work and zero total defined explicitly', () => {
  assert.equal(pipelineCost(100, 20, 20, 4, 2).speedup, 140 / 55)
  assert.equal(pipelineCost(0, 0, 0, 4, 2).speedup, null)
  for (const fixed of [0, 20, 100]) for (const d of [1, 2, 4, 8]) for (const v of [1, 2, 4]) {
    const r = pipelineCost(100, 20, fixed, d, v)
    assert.ok(r.after <= r.before && r.after >= fixed)
    assert.ok(r.speedup <= Math.max(d, v))
  }
})
test('time correction cannot repair missing identities, missing events or reversed order', () => {
  for (let delay = -400; delay <= 400; delay += 50) for (const swap of [false, true]) for (const reverse of [false, true]) for (const omit of [false, true]) for (const correct of [false, true]) {
    const r = timelineEvidence(delay, swap, reverse, omit, correct)
    assert.equal(r.rows.length, 3); assert.equal(r.denominator, 3)
    assert.equal(r.audio.length, omit ? 2 : 3)
    assert.equal(r.joint, r.rows.filter(x => x.audio && x.audio.actor === x.visual.actor && Math.abs(x.audio.time - r.correction - x.visual.time) <= 80).length)
    if (swap || omit || reverse) assert.ok(r.joint < 3)
    if (!swap && !omit && !reverse && correct) assert.equal(r.joint, 3)
  }
  assert.equal(timelineEvidence(250).joint, 0)
  assert.equal(timelineEvidence(250, true, false, false, true).joint, 1)
  assert.equal(timelineEvidence(0, false, true, true, true).joint, 0)
})
test('mean equality does not determine threshold rates; empty counts remain undefined', () => {
  const a = ratingDistribution([0, 0, 80, 0, 20]), b = ratingDistribution([0, 30, 0, 70, 0])
  assert.equal(a.mean, b.mean); assert.deepEqual(a.rates, [1, .2, .2]); assert.deepEqual(b.rates, [.7, .7, 0])
  assert.deepEqual(ratingDistribution([0, 0, 0, 0, 0]), { total: 0, mean: null, rates: [null, null, null] })
})
test('joint success requires matched populations and preserves the six marginal denominators', () => {
  for (let shift = 0; shift <= 10; shift++) {
    const r = originalOverlap(shift), b = jointBounds(r.marginal)
    assert.equal(r.joint, (90 - 5 * shift) / 100)
    assert.ok(r.joint + 1e-12 >= b.lower && r.joint <= b.upper)
  }
  assert.equal(jointBounds(VIDEO_REPORT.t2v, false), null)
  assert.ok(Math.abs(jointBounds(VIDEO_REPORT.t2v).lower - .4982) < 1e-12)
  assert.ok(Math.abs(jointBounds(VIDEO_REPORT.i2v).lower - .4881) < 1e-12)
})
test('historical values match separately reviewed research table rows', () => {
  const path = 'research/seed-video-primary-v1/tables-extracted-v3.json'
  const tables = JSON.parse(readInput(path, skippedInputs([path], key => key === path))).tables
  const values = (t, row) => tables[t].rows[row].values.map(x => Number(x.replace('%', '')))
  assert.equal(VIDEO_REPORT.aesthetic15.mean, values('1', 4)[2]); assert.equal(VIDEO_REPORT.aesthetic20.mean, values('1', 5)[2])
  const near = (a, b) => { assert.equal(a.length, b.length); a.forEach((x, i) => assert.ok(Math.abs(x - b[i]) < 1e-12)) }
  for (const [key, row] of [['aesthetic15', 4], ['aesthetic20', 5]]) near(VIDEO_REPORT[key].rates, [0, 6, 12].map(i => values('2', row + i)[2] / 100))
  near(VIDEO_REPORT.t2v, values('2', 5).map(x => x / 100)); near(VIDEO_REPORT.i2v, values('10', 5).map(x => x / 100))
  assert.deepEqual(VIDEO_REPORT.support, [0, 1, 2, 3].map(c => tables['25'].rows.filter(r => r.values[c] === '✓').length))
})
test('numeric guards reject nonfinite, sparse, typed and out-of-range inputs', () => {
  for (const bad of [NaN, Infinity, -1, '1', true, null, undefined]) {
    assert.throws(() => pipelineCost(bad, 20, 20, 4, 2))
    assert.throws(() => ratingDistribution([bad, 0, 0, 0, 0]))
  }
  assert.throws(() => ratingDistribution(Array(5))); assert.throws(() => jointBounds(Array(6)))
  assert.throws(() => originalOverlap(1.5)); assert.throws(() => timelineEvidence(500)); assert.throws(() => timelineEvidence(0, 1))
})
