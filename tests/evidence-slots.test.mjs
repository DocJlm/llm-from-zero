import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { evidenceSlots } from '../docs/.vitepress/theme/utils/evidence-slots.mjs'

const fixture = new URL('../labs/92-rag-evaluation/metric-cases.json', import.meta.url)
const h08 = JSON.parse(readFileSync(fixture)).cases.find(c => c.case_id === 'H08')

test('H08 的空位可以填上 D，找回的原件数仍为一', () => {
  assert.deepEqual(h08.ranking, ['A', 'A_copy', 'D'])
  assert.deepEqual(h08.groups, { A:'G1', A_copy:'G1', B:'G2', D:'G3' })
  assert.deepEqual(h08.grades, { A:3, A_copy:3, B:2, D:0 })
  const rows = evidenceSlots(h08.ranking[2])
  assert.deepEqual(rows.map(r => r.ids), [['A','A_copy'], ['A'], ['A','D']])
  assert.deepEqual(rows.map(r => r.fraction), ['2/3','1/2','1/2'])
})

test('只换第三名，只有先去重的列表能够得到 B', () => {
  const initial = evidenceSlots('D')
  const changed = evidenceSlots('B')
  assert.deepEqual(changed.slice(0,2), initial.slice(0,2))
  assert.deepEqual(changed[2].ids, ['A','B'])
  assert.equal(changed[2].fraction, '2/2')
  assert.deepEqual(evidenceSlots('D'), initial)
  assert.throws(() => evidenceSlots('A_copy'), RangeError)
})
