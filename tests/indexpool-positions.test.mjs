import test from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { comparePositions } from '../docs/.vitepress/theme/utils/indexpool-positions.mjs'

const path = 'docs/public/labs/133-index-pool/'
const data = JSON.parse(readFileSync('docs/.vitepress/theme/data/indexpool-positions.json'))
const report = JSON.parse(readFileSync(path+'training-summary-v1.json'))
const totals = ({ up, down, equal, gain, loss }) => [up, down, equal, gain, loss]

test('全部 320 次查询按序列复算，256 个序列均值与包内摘要记录一致', () => {
  assert.equal(createHash('sha256').update(readFileSync(path+'indexpool-v1.zip')).digest('hex'), data.archive)
  assert.deepEqual(data.ids, report.uniform_pool_test.sequence_ids)
  for (const { seed, selected_step, test: original } of report.runs) {
    assert.equal(selected_step, 256)
    const r = comparePositions(data, seed)
    assert.equal(r.denominator, 2560)
    assert.equal(r.queries.after / r.denominator, original.mean_top8_recall)
    assert.equal(r.queries.before / r.denominator, report.uniform_pool_test.mean_top8_recall)
    assert.equal(r.queries.delta, r.sequences.delta)
    assert.deepEqual(data.ids, original.sequence_ids)
    for (const [i, seq] of r.bySequence.entries()) {
      assert.equal(seq.before, Math.round(40 * report.uniform_pool_test.per_sequence_KL_recall_mass[i][1]))
      assert.equal(seq.after, Math.round(40 * original.per_sequence_KL_recall_mass[i][1]))
      for (const q of seq.probes) {
        for (const method of [q.gate, q.uniform]) {
          const expected = q.top.filter(x => method.cards.includes(Math.floor(x / 4)))
          assert.deepEqual(method.found, expected)
          assert.equal(new Set(method.positions).size, 8)
        }
        assert.equal(q.gained.length - q.lost.length, q.delta)
      }
    }
  }
})

test('相同总分允许不同成员，按序列合并后方向相反的变化会抵消', () => {
  for (const [seed, changed, tied, byQuery, bySequence] of [
    [133,32,15,[8,9,303,10,10],[5,5,54,8,8]],
    [134,39,22,[6,11,303,8,13],[5,10,49,8,13]],
    [135,35,18,[8,9,303,10,10],[5,6,53,8,8]],
  ]) {
    const r = comparePositions(data, seed)
    assert.equal(r.different, changed)
    assert.equal(r.swapped, tied)
    assert.deepEqual(totals(r.queries), byQuery)
    assert.deepEqual(totals(r.sequences), bySequence)
    const q = r.bySequence.find(x => x.id === 354).probes[2]
    assert.equal(q.prefix, 64)
    assert.deepEqual(q.uniform.found, [5,57])
    assert.deepEqual(q.gate.found, [5,10])
    assert.deepEqual(q.gained, [10])
    assert.deepEqual(q.lost, [57])
  }
  const seq = comparePositions(data,133).bySequence.find(x => x.id === 325)
  assert.deepEqual(seq.probes.map(q=>q.delta), [0,1,0,0,-1])
  assert.equal(seq.before, seq.after)
})

test('对照拒绝未来位置、重复分组、缺记录和错误总数', () => {
  for (const change of [
    d=>{d.teacher[0][0]=16}, d=>{d.groups.uniform[0]=[0,0]},
    d=>{d.groups[133][0]=[0,4]}, d=>{d.hits[133]++}, d=>{d.ids.pop()},
  ]) {
    const bad = structuredClone(data)
    change(bad)
    assert.throws(()=>comparePositions(bad,133))
  }
})
