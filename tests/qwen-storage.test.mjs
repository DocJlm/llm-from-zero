import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { storageRows } from '../docs/.vitepress/theme/utils/qwen-storage.mjs'

const read = name => readFileSync(new URL('../' + name, import.meta.url))
const bytes = read('research/reading/qwen4-shards-20261227.json')
const { profiles } = JSON.parse(bytes)
const audit = JSON.parse(read('research/reading/qwen4-pieces-20261227.json'))
const data = JSON.parse(read('docs/.vitepress/theme/data/qwen-storage.json'))
const lab = read('docs/zh-cn/labs/qwen3.md').toString()

test('three local figures use the 80 pinned file headers without shipping the header list', () => {
  assert.equal(createHash('sha256').update(bytes).digest('hex'), audit.source)
  assert.deepEqual(Object.keys(data), ['v35', 'v4', 'fp8'])
  const rows = storageRows(data).rows
  assert.deepEqual(rows.map(r => r.files), [14, 33, 33])
  for (const row of rows) {
    const original = profiles[row.key]
    assert.equal(data[row.key].version, original.revision)
    assert.deepEqual(data[row.key].components, original.byGroup)
    assert.equal(row.total, original.total)
    assert.equal(row.header, original.files.reduce((n,f) => n + f.prefixBytes, 0))
    assert.equal(row.total + row.header, original.files.reduce((n,f) => n + f.bytes, 0))
    assert.equal(row.files, original.files.length)
  }
})

test('the table and all other entries reconstruct every stored tensor at the same scale', () => {
  for (const [unit, divisor] of [['GB',1e9], ['GiB',2 ** 30]]) {
    const [all, table, rest] = ['all','ngram','rest'].map(mode => storageRows(data,mode,unit))
    assert.equal(table.share, '98.1')
    assert.equal(all.gap, audit.arithmetic.extra)
    assert.equal(table.gap, 128 * 1250028 * 128 * 2)
    assert.equal(rest.gap, audit.arithmetic.rest)
    assert.equal(table.rows[0].bytes, 0)
    assert.equal(table.rows[2].bytes, table.rows[1].bytes / 2 + 2)
    assert.equal(all.rows[2].bytes - all.rows[1].bytes / 2, audit.arithmetic.fp8AboveHalf)
    for (const view of [all,table,rest]) {
      assert.equal(view.limit, profiles.v4.total)
      assert.equal(view.difference,(view.gap / divisor).toFixed(3))
      for (const r of view.rows) {
        assert.equal(r.value, (r.bytes / divisor).toFixed(3))
        assert.ok(r.bytes >= 0 && r.bytes <= view.limit)
      }
    }
    for (let i=0; i<3; i++) assert.equal(all.rows[i].bytes, table.rows[i].bytes + rest.rows[i].bytes)
  }
  assert.throws(() => storageRows(data,'wrong'), RangeError)
  assert.throws(() => storageRows(data,'rest','bits'), RangeError)
  const bad=structuredClone(data)
  bad.fp8.components.ngram=-1
  assert.throws(() => storageRows(bad), RangeError)
})

test('Lab24 distinguishes printed examples, a control token and counted scale metadata', () => {
  assert.deepEqual(audit.text.lengths,[36,37])
  for(const seq of audit.text.segments) assert.ok(lab.includes(seq.join('、')))
  assert.ok(lab.includes(String(audit.text.control)))
  assert.deepEqual(profiles.fp8.scaleElements,{F32:2015232,BF16:1})
  const accounting = profiles.fp8.byDtype
  assert.equal(accounting.F32 * 4 + accounting.BF16 * 2 + accounting.I64 * 8 + accounting.F8_E4M3, profiles.fp8.total)
  assert.ok(lab.includes(profiles.fp8.total+' '+audit.arithmetic.fp8AboveHalf))
  assert.ok(lab.includes(String(profiles.fp8.stored)))
})
