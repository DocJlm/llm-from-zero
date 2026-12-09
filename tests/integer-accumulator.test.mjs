import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import { accumulate, examples } from '../docs/.vitepress/theme/utils/integerAccumulator.mjs'

const record = JSON.parse(readFileSync(new URL('../labs/77-affine-quantization/outputs/rational-report.json', import.meta.url))).scalar_affine

test('the scalar example stops at five codes, before the packing pad', () => {
  assert.equal(record.true_count, 5)
  assert.equal(record.zero_point, 4)
  assert.equal(record.scale.exact, '1/4')
  assert.deepEqual(examples[0].w, record.unpacked_valid_codes)
  assert.deepEqual(examples[1].x, examples[0].w)
  assert.deepEqual(examples[0].x, [15,15,4,15,15])
  assert.equal(record.packed_hex, '0146f4')
})

test('a correct final wrap can hide the first overflowing prefix', () => {
  const a = accumulate(examples[0], 8, true)
  assert.equal(a.first, 2)
  assert.deepEqual(a.steps.map(r => [r.exact,r.wrap,r.clip]), [
    [121,121,121],[143,-113,127],[143,-113,127],[110,110,94],[66,66,50]
  ])
  assert.equal(accumulate(examples[0], 8, false).first, 0)
  assert.equal(accumulate(examples[0], 9, true).first, 0)
  assert.equal(accumulate(examples[1], 8, true).steps.at(-1).wrap, -106)
  assert.equal(accumulate(examples[2], 10, false).first, 5)
  assert.equal(accumulate(examples[2], 11, true).first, 0)
})

test('compare every step with BigInt and a separate clipping recurrence', () => {
  for (const example of examples) for (const bits of [8,9,10,11]) for (const reverse of [false,true]) {
    const r = accumulate(example,bits,reverse)
    let sum = 0n, bounded = 0n, first = 0
    const min = -(2n ** BigInt(bits-1)), max = -min - 1n
    for (const [i, step] of r.steps.entries()) {
      const j = reverse ? 4-i : i
      const term = BigInt(example.w[j]-4) * BigInt(example.x[j]-4)
      sum += term
      bounded += term
      if (bounded < min) bounded = min
      if (bounded > max) bounded = max
      const outside = sum < min || sum > max
      if (outside && !first) first = i + 1
      assert.deepEqual(step,{term:j+1,product:Number(term),exact:Number(sum),
        wrap:Number(BigInt.asIntN(bits,sum)),clip:Number(bounded),outside})
    }
    assert.equal(r.first,first)
  }
})
