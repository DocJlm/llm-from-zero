import test from 'node:test'
import assert from 'node:assert/strict'
import { estimateMemory, GiB } from '../docs/.vitepress/theme/utils/memory-estimate.mjs'

const bytes = (result, key) => result.rows.find(row => row.key === key)?.bytes ?? 0

test('GQA example: 7B BF16 weights and exactly 512 MiB of KV', () => {
  const r = estimateMemory()
  assert.equal(bytes(r, 'weights'), 14e9)
  // 2 K/V × 32 layers × 8 heads × 128 elements × 4096 tokens × 2 bytes.
  assert.equal(bytes(r, 'kv'), 512 * 2 ** 20)
  assert.equal(r.tensorBytes, 14e9 + GiB / 2)
})

test('KV grows with both cached length and independently held sequences', () => {
  const base = estimateMemory()
  const r = estimateMemory({ sequences: 3, context: 8192 })
  assert.equal(bytes(r, 'kv'), 6 * bytes(base, 'kv'))
  assert.equal(bytes(r, 'weights'), bytes(base, 'weights'))
  const mha = estimateMemory({ kvHeads: 32 })
  assert.equal(bytes(mha, 'kv'), 4 * bytes(base, 'kv'))
})

test('precision affects weights separately from cache', () => {
  const r = estimateMemory({ weightBits: 4 })
  assert.equal(bytes(r, 'weights'), 3.5e9)
  assert.equal(bytes(r, 'kv'), GiB / 2)
  assert.ok(r.caveats.some(s => s.includes('比例尺')))
})

test('explicit mixed-precision accounting distinguishes 16 and 18 bytes', () => {
  const c = { mode: 'full', parametersB: 1, gradientBits: 16, masterCopy: true }
  assert.equal(estimateMemory(c).tensorBytes, 16e9)
  assert.equal(estimateMemory({ ...c, gradientBits: 32 }).tensorBytes, 18e9)
  assert.equal(estimateMemory({ ...c, masterCopy: false }).tensorBytes, 12e9)
  assert.equal(estimateMemory({ ...c, weightBits: 32, gradientBits: 32 }).tensorBytes, 16e9)
})

test('ZeRO divides only the states partitioned at its selected stage', () => {
  const c = { mode: 'full', parametersB: 1, gradientBits: 16, ranks: 4 }
  const ddp = estimateMemory(c)
  const z1 = estimateMemory({ ...c, zeroStage: 1 })
  const z2 = estimateMemory({ ...c, zeroStage: 2 })
  const z3 = estimateMemory({ ...c, zeroStage: 3 })
  assert.equal(ddp.tensorBytes, 16e9)
  assert.equal(z1.tensorBytes, 7e9) // 2 weights + 2 gradients + (8 moments + 4 master)/4
  assert.equal(z2.tensorBytes, 5.5e9)
  assert.equal(z3.tensorBytes, 4e9)
  for (const key of ['weights', 'gradients', 'optimizer', 'master']) {
    assert.equal(bytes(z3, key) * 4, bytes(ddp, key))
  }
  assert.equal(estimateMemory({ ...c, zeroStage: 3, ranks: 1 }).tensorBytes, ddp.tensorBytes)
})

test('LoRA adds adapter weights, and trains only adapter states', () => {
  const r = estimateMemory({ mode: 'adapter', parametersB: 7, weightBits: 4,
    adapterMillions: 10, adapterBits: 32, gradientBits: 32, ranks: 8 })
  assert.equal(r.trainable, 10e6)
  assert.equal(bytes(r, 'weights'), 3.5e9)
  assert.equal(bytes(r, 'adapter'), 40e6)
  assert.equal(bytes(r, 'gradients'), 40e6)
  assert.equal(bytes(r, 'optimizer'), 80e6)
  assert.equal(bytes(r, 'master'), 0)
  assert.equal(r.tensorBytes, 3.66e9)
})

test('extra budget is separate and uses GiB; no binary fits verdict', () => {
  const r = estimateMemory({ extraGiB: 2, deviceGiB: 1 })
  assert.equal(r.accountedBytes - r.tensorBytes, 2 * GiB)
  assert.ok(r.remainingBytes < 0)
  assert.equal('fits' in r, false)
})

test('invalid values and unsupported combinations cannot silently estimate', () => {
  for (const parametersB of ['', null, false, -1, NaN, Infinity]) assert.throws(() => estimateMemory({ parametersB }))
  assert.throws(() => estimateMemory({ layers: 1.5 }))
  assert.throws(() => estimateMemory({ mode: 'full', weightBits: 4 }))
  assert.throws(() => estimateMemory({ mode: 'adapter', zeroStage: 3 }))
  assert.throws(() => estimateMemory({ mode: 'full', masterCopy: 'false' }))
})
