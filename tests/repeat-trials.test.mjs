import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { distribution, lastMove } from '../docs/.vitepress/theme/utils/repeat-trials.mjs'

const ref = JSON.parse(readFileSync(new URL('../labs/203-repeat-trials/reference.json', import.meta.url)))

test('the task histogram reproduces every stored offline distribution', () => {
  assert.equal(ref.kind, 'constructed')
  assert.equal(lastMove, 110)
  assert.equal(ref.rows.length, lastMove + 1)
  let previous = 0
  for (let n = 0; n <= lastMove; ++n) {
    const data = distribution(n)
    const [step, grouped, independent, ...counts] = ref.rows[n]
    assert.equal(n, step)
    assert.equal(data.task, grouped.toFixed(4))
    assert.equal(data.attempt, independent.toFixed(4))
    assert.deepEqual(data.bins, counts)
    assert.equal(data.bins.reduce((sum,c) => sum + c, 0), 70)
    assert.equal(data.bins.reduce((sum,c,k) => sum + c*k, 0), 555)
    assert.equal(data.total, 555)
    assert.equal(data.percent, '79.3')
    assert.ok(Number(data.task) > previous)
    previous = Number(data.task)
  }
})

test('one success moves from the first nonempty to the last nonfull question', () => {
  let current = [...Array(5).fill(7), ...Array(65).fill(8)]
  for (let n = 0; n <= lastMove; n++) {
    assert.deepEqual(distribution(n).row, current)
    if (n === lastMove) break
    const right = 69 - [...current].reverse().findIndex(x => x < 10)
    const left = current.findIndex(x => x > 0)
    assert.ok(left < right)
    current[left]--
    current[right]++
  }
  assert.deepEqual(current, [...Array(14).fill(0), 5, ...Array(55).fill(10)])
})

test('the textual description is sufficient without the chart', () => {
  assert.equal(distribution(0).description, '5 题各对 7 次，65 题各对 8 次')
  assert.equal(distribution(lastMove).description, '14 题各对 0 次，1 题各对 5 次，55 题各对 10 次')
  assert.equal(distribution(55).task, '3.4432')
})

test('out-of-range and coerced steps cannot produce a chart', () => {
  for (const x of [-1, 111, '5', true, null, undefined, NaN, Infinity, 0.5]) {
    assert.throws(() => distribution(x), RangeError)
  }
})
