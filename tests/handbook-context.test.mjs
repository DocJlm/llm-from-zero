import assert from 'node:assert/strict'
import test from 'node:test'
import { assembleHandbook } from '../docs/.vitepress/theme/utils/handbook-context.mjs'

test('the retrieved version can disappear before a prompt is assembled', () => {
  const old = assembleHandbook(0, 50)
  assert.deepEqual(old.rows.map(r => [r.id, r.cost, r.kept, r.left]), [
    ['v1', 24, true, 26], ['v2', 32, false, 26], ['form', 14, true, 12]
  ])
  assert.deepEqual(old.included.map(r => r.id), ['v1', 'form'])
  assert.equal(old.outcome, 'skipped')
  assert.equal(old.used, 38)
  assert.ok(!old.included.some(r => r.text.includes('19:30')))
  const newer = assembleHandbook(1, 50)
  assert.deepEqual(newer.included.map(r => r.id), ['v2', 'form'])
  assert.equal(newer.used, 46)
  assert.equal(newer.outcome, 'present')
  assert.match(newer.included[0].text, /周五 19:30，替代 v1/)
})

test('a larger input can fit a second extract but cannot recover a retrieval miss', () => {
  for (const order of [0, 1]) {
    assert.equal(assembleHandbook(order, 55).used, order === 0 ? 38 : 46)
    const exact = assembleHandbook(order, 56)
    assert.equal(exact.used, 56)
    assert.deepEqual(exact.included.map(r => r.id).sort(), ['v1', 'v2'])
    assert.equal(exact.rows[2].left, 0)
    assert.equal(assembleHandbook(order, 70).included.length, 3)
  }
  for (const budget of [50, 56, 70]) {
    const miss = assembleHandbook(2, budget)
    assert.equal(miss.outcome, 'missing')
    assert.equal(miss.used, 38)
    assert.deepEqual(miss.included.map(r => r.id), ['v1', 'form'])
  }
})

test('a whole excerpt or nothing is sent, with no cross-request state', () => {
  for (const order of [0, 1, 2]) {
    for (let budget = 0; budget <= 71; budget++) {
      const run = assembleHandbook(order, budget)
      let left = budget
      for (const row of run.rows) {
        assert.equal(row.kept, row.cost <= left)
        if (row.kept) left -= row.cost
        assert.equal(row.left, left)
      }
      assert.equal(run.used, run.included.reduce((n, r) => n + r.cost, 0))
      assert.equal(run.used + left, budget)
    }
  }
  assembleHandbook(0, 70).rows[0].text = '临时改动'
  assert.match(assembleHandbook(0, 70).rows[0].text, /周四/)
  for (const arg of [-1, 1.5, NaN, '50', Infinity]) assert.throws(() => assembleHandbook(1, arg), RangeError)
  assert.throws(() => assembleHandbook(3, 50), RangeError)
})
