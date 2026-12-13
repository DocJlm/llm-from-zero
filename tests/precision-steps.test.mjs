import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { precisionSteps } from '../docs/.vitepress/theme/utils/precision-steps.mjs'

const file = new URL('../labs/92-rag-evaluation/metric-cases.json', import.meta.url)
const { cases } = JSON.parse(readFileSync(file))
const [h01, h02] = cases

test('平均精度起点和两道题都与 Lab92 对应', () => {
  const initial = precisionSteps(1, 3)
  assert.deepEqual(initial.rows.map(row => row.id), h01.ranking)
  assert.deepEqual(h01.grades, { A: 3, B: 2, C: 1, D: 0 })
  assert.equal(h02.case_id, 'H02')
  assert.deepEqual(h02.ranking, ['E'])
  assert.deepEqual(h02.grades, { E: 1, F: 0 })
  assert.deepEqual(initial.terms, ['1/2', '2/3'])
  assert.equal(initial.ap, '7/18')
  assert.equal(initial.mapWithH02, '25/36')
})

test('四个位置和四种截断都用三份相关材料作分母', () => {
  const answers = [
    ['0', '1/6', '7/18', '23/36'],
    ['1/3', '1/3', '5/9', '29/36'],
    ['1/3', '2/3', '2/3', '11/12'],
    ['1/3', '2/3', '1', '1']
  ]
  const number = s => {
    const [n, d = 1] = s.split('/').map(Number)
    return n / d
  }
  for (let d = 1; d <= 4; d++) for (let k = 1; k <= 4; k++) {
    const r = precisionSteps(d, k)
    assert.equal(r.ap, answers[d-1][k-1])
    assert.equal(r.hits, k - Number(d <= k))
    assert.equal(r.rows[d-1].id, 'D')
    assert.equal(r.rows.filter(x => x.id !== 'D').map(x => x.id).join(''), 'BAC')
    assert.equal(r.terms.length, r.hits)
    assert.equal(number(r.precision), r.hits / k)
    assert.equal(number(r.rr), d !== 1 ? 1 : k === 1 ? 0 : .5)
    assert.ok(Math.abs(number(r.mapWithH02) - (number(r.ap)+1)/2) < 1e-12)
    for (const row of r.rows) {
      assert.equal(row.included, row.rank <= k)
      if (!row.included) assert.equal(row.contribution, '—')
      if (!row.earns) assert.equal(row.fill, 0)
      if (row.earns) assert.equal(row.fill, number(row.contribution))
    }
  }
})

test('前两次命中之间插入 D，P 和 RR 不动，AP 会变', () => {
  const [slow, fast] = [2, 3].map(d => precisionSteps(d, 3))
  for (const key of ['precision', 'rr']) assert.equal(slow[key], fast[key])
  assert.equal(slow.ap, '5/9')
  assert.equal(fast.ap, '2/3')
})

test('名次与深度拒绝非整数和越界输入', () => {
  for (const v of [undefined, null, false, true, NaN, -1, 0, '3', 1.5, 5, Infinity]) {
    assert.throws(() => precisionSteps(v, 2), RangeError)
    assert.throws(() => precisionSteps(1, v), RangeError)
  }
})
