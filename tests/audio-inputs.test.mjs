import { test } from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { frameGeometry, windowBounds, windowValid, maskGeometry, toyMel, residualQuantize, fixedWidthRate, authoredAttention } from '../docs/.vitepress/theme/utils/audio-inputs.mjs'
const saved = JSON.parse(fs.readFileSync(new URL('../docs/.vitepress/theme/data/audio-input-examples.json', import.meta.url)))
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-12, a + ' != ' + b)

test('three explicit window protocols preserve their different counts', () => {
  assert.deepEqual(['valid', 'center', 'whisper'].map(p => frameGeometry(16000, p).frames), [98, 101, 100])
  assert.equal(frameGeometry(480000).frames, 3000)
  assert.equal(frameGeometry(16001).frames, 100)
  assert.deepEqual(windowBounds(99), { index: 99, start: 15640, stop: 16040, center: 15840 })
  assert.deepEqual(windowBounds(0, false), { index: 0, start: 0, stop: 400, center: 200 })
  assert.throws(() => frameGeometry(NaN)); assert.throws(() => frameGeometry(200))
  assert.throws(() => frameGeometry(16000, 'other'))
})

test('all3000 positions agree with the three frozen Python masks', () => {
  for (const [policy, record] of Object.entries(saved.masks.saved_policies)) {
    const reference = new Set(record.valid_indices)
    for (let i = 0; i < 3000; i++) assert.equal(windowValid(i, 16000, policy), reference.has(i), policy + '/' + i)
  }
  const g = maskGeometry(16000)
  assert.deepEqual(Object.values(g.counts), [100, 97, 102])
  assert.deepEqual([g.convolutionGeometry.allCenter, g.convolutionGeometry.allWhole, g.convolutionGeometry.anyCenter],
    saved.masks.saved_conv_geometry.counts_all_center_all_whole_any_center)
  assert.deepEqual(Object.values(maskGeometry(8000).counts), [50, 47, 52])
  assert.equal(maskGeometry(16001).counts.center, 101) // nominal center policy differs from raw frontend deletion
  assert.throws(() => windowValid(1, 16000, 'undefined')); assert.throws(() => maskGeometry(-1))
})

test('toy power projection distinguishes absolute/relative floors and no hard[-1,1] clipping', () => {
  assert.deepEqual(toyMel([0, 0, 0, 0]).normalized, [-1.5, -1.5])
  assert.deepEqual(toyMel([0, 0, 1, 1]).normalized, [-1, 1])
  const solved = toyMel([1, 9, 0, 1e-12])
  near(solved.normalized[0], 1.1747425010840047); near(solved.normalized[1], -.8252574989159953)
  assert.throws(() => toyMel([0, 0, -1, 1])); assert.throws(() => toyMel([Infinity, 0, 0, 0]))
})

test('residual sum matches saved original authored cases and allows the documented counterexample', () => {
  const source = JSON.stringify(saved.codec.authored_codebooks)
  for (let n = 1; n <= 3; n++) {
    const result = residualQuantize(saved.codec.authored_target, saved.codec.authored_codebooks, n)
    const expected = saved.codec.saved_rvq_steps[n - 1]
    assert.equal(result.indices.at(-1), expected.index)
    result.reconstruction.forEach((x, i) => near(x, expected.reconstruction[i]))
    near(result.squaredError, expected.squared_error)
  }
  assert.equal(JSON.stringify(saved.codec.authored_codebooks), source)
  const bad = residualQuantize([1.2], [[[0], [1]], [[1], [2]]], 2)
  near(bad.squaredError, .64)
  assert.throws(() => residualQuantize([1], [[[0, 1]]], 1))
})

test('bare fixed-width rate counts integer code width, byte rounding, and joint stereo once', () => {
  assert.equal(fixedWidthRate(75, 2).bitsPerSecond, 1500)
  assert.equal(fixedWidthRate(75, 2).oneSecondPayloadBytes, 188)
  assert.equal(fixedWidthRate(150, 4).bitsPerSecond, 6000)
  assert.equal(fixedWidthRate(50, 2, 1000).bitsPerIndex, 10)
  assert.equal(fixedWidthRate(50, 2, 1025).bitsPerIndex, 11)
  assert.throws(() => fixedWidthRate(75, 2.5)); assert.throws(() => fixedWidthRate(75, 2, 0))
})

test('key masking/query zeroing/effective denominator independently affect the authored attention example', () => {
  const ref = saved.masks.authored_attention
  const plain = authoredAttention({ keyMask: false })
  plain.outputs.forEach((v, i) => near(v, ref.unmasked_outputs[i]))
  const masked = authoredAttention()
  masked.outputs.forEach((v, i) => near(v, ref.key_masked_outputs[i]))
  near(authoredAttention({ zeroQuery: true }).pooled, ref.pool_over_all_queries_after_zeroing)
  near(authoredAttention({ validDenominator: true }).pooled, ref.pool_only_valid_queries)
  near(authoredAttention({ zeroQuery: true, validDenominator: true }).pooled, ref.pool_only_valid_queries)
  for (const w of masked.weights) { near(w.reduce((a, b) => a + b, 0), 1); assert.equal(w[2], 0); assert.equal(w[3], 0) }
})
