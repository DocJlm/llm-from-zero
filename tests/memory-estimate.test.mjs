import test from 'node:test'
import assert from 'node:assert/strict'
import { estimateMemory, GiB, memoryFigure } from '../docs/.vitepress/theme/utils/memory-estimate.mjs'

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

const trillion = { mode: 'full', parametersB: 1000, ranks: 1024, gradientBits: 16,
  zeroStage: 3, groupParameters: 2 ** 29, deviceGiB: 16 }

test('ZeRO Table 1 grid agrees with an integer ledger before display rounding', () => {
  for (const parametersB of [7.5, 128, 1000]) {
    const p = BigInt(parametersB * 1e9)
    for (const ranks of [1, 4, 16, 64, 256, 1024]) {
      for (const zeroStage of [1, 2, 3]) {
        const factor = BigInt(ranks)
        const copies = [zeroStage === 3 ? 1n : factor, zeroStage >= 2 ? 1n : factor, 1n, 1n, 1n]
        const sizes = [2n, 2n, 4n, 4n, 4n]
        const allRanks = sizes.reduce((sum, size, i) => sum + p * size * copies[i], 0n)
        const result = estimateMemory({ ...trillion, parametersB, ranks, zeroStage })
        assert.equal(BigInt(result.tensorBytes * ranks), allRanks)
        assert.equal(result.remainingBytes, 16 * GiB - Number(allRanks) / ranks)
      }
    }
  }
  assert.equal(estimateMemory({ ...trillion, ranks: 64 }).tensorBytes, 250e9)
  assert.equal(estimateMemory(trillion).tensorBytes, 15625000000)
})

test('Full gathered groups coexist with retained shards, independent of rank count', () => {
  for (const ranks of [64, 1024]) {
    for (const weightBits of [16, 32]) {
      const c = { ...trillion, ranks, weightBits }
      const base = estimateMemory(c)
      for (const gatherGroups of [1, 2]) {
        const result = estimateMemory({ ...c, gatherGroups, extraGiB: 0.25 })
        const added = gatherGroups * (weightBits / 16) * GiB
        assert.equal(bytes(result, 'gather'), added)
        assert.equal(result.tensorBytes, base.tensorBytes + added)
        assert.equal(result.accountedBytes, base.tensorBytes + added + GiB / 4)
        assert.equal(bytes(result, 'weights'), bytes(base, 'weights'))
        assert.equal(result.rows.reduce((s, r) => s + r.bytes, 0), result.accountedBytes)
      }
    }
  }
})

test('16 GB, 16 GiB, and the last byte are different capacity checks', () => {
  const { deviceGiB, ...config } = trillion
  const r = estimateMemory({ ...config, gatherGroups: 1, deviceGB: 16 })
  assert.equal(r.capacityBytes, 16e9)
  assert.equal(r.remainingBytes, -698741824)
  const x = estimateMemory({ ...trillion, gatherGroups: 1 })
  assert.equal(x.remainingBytes, 481127360)
  assert.equal(estimateMemory({ ...trillion, gatherGroups: 2 }).remainingBytes, -592614464)
  for (const delta of [-1, 0, 1]) {
    const exact = estimateMemory({ ...config, deviceGiB: (15625000000 + delta) / GiB })
    assert.equal(exact.remainingBytes, delta)
    assert.equal(memoryFigure(Math.abs(delta)), delta ? '小于 0.001' : '0.000')
  }
  assert.equal(memoryFigure(15625000000), '14.552')
  assert.equal(memoryFigure(15625000000, 1e9), '15.625')
  assert.equal(memoryFigure(GiB / 1000), '0.001')
})

test('No incompatible groups, duplicate capacity units or oversized groups', () => {
  for (const bad of [{ mode: 'inference' }, { mode: 'adapter' }, { zeroStage: 2 },
    { ranks: 1 }, { gatherGroups: 0.5 }, { gatherGroups: 3 }, { gatherGroups: '' },
    { groupParameters: 12.5 }, { groupParameters: 0 }, { groupParameters: '' },
    { gatherGroups: 2, groupParameters: 500000000001 }, { deviceGB: 16 }]) {
    assert.throws(() => estimateMemory({ ...trillion, gatherGroups: 1, ...bad }))
  }
  for (const deviceGB of ['', null, 0, Infinity]) assert.throws(() => estimateMemory({ deviceGB }))
  const inactive = estimateMemory({ ...trillion, groupParameters: '' })
  assert.equal(bytes(inactive, 'gather'), 0)
  assert.equal(estimateMemory({ ...trillion, gatherGroups: 2, groupParameters: 5e11 }).tensorBytes, 15625000000 + 2e12)
})
