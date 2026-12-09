import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { splitAt } from '../docs/.vitepress/theme/utils/document-splits.mjs'

const file = new URL('../research/first-edition-review/math-reader-bundle.json', import.meta.url)
const { cases } = JSON.parse(readFileSync(file, 'utf8'))

test('all training sets and validation decisions agree with the extracted Python lab', () => {
  assert.equal(cases.length, 70)
  const counts = [0, 0, 0, 0, 0]
  cases.forEach((expected, i) => {
    const result = splitAt(i + 1)
    assert.deepEqual(result, expected)
    counts[result.correct]++
  })
  assert.deepEqual(counts, [2, 0, 44, 0, 24])
})

test('a single training exchange changes the explanation for D2 while both scores stay perfect', () => {
  const a = splitAt(2), b = splitAt(21)
  assert.deepEqual(a.train.filter(id => !b.train.includes(id)), ['A2'])
  assert.deepEqual(b.train.filter(id => !a.train.includes(id)), ['D1'])
  const d2 = r => r.checks.find(x => x.id === 'D2')
  assert.deepEqual([a, b].map(r => [r.correct, d2(r).guess, d2(r).lookup]), [[4,0,false], [4,0,true]])
  assert.deepEqual([2, 21, 18].map(n => [splitAt(n, 0).correct, splitAt(n, 1).correct]), [[4,2],[4,4],[2,4]])
})

test('changing a tied vote flips 48 decisions but only 16 scores', () => {
  let flips = 0, onlyZero = 0, onlyOne = 0, both = 0
  const totals = [0, 0]
  for (const original of cases) {
    const a = splitAt(original.case, 0)
    const b = splitAt(original.case, 1)
    assert.deepEqual(a, original)
    assert.deepEqual(a.train, b.train)
    assert.deepEqual(a.shared, b.shared)
    const tied = a.train.filter(id => 'AD'.includes(id[0])).length === 2
    assert.equal(b.fallback, tied ? 1 : a.fallback)
    for (const [i, row] of a.checks.entries()) {
      const changed = tied && !row.lookup
      const expected = changed ? { ...row, guess: 1, correct: !row.correct } : row
      assert.deepEqual(b.checks[i], expected)
      if (changed) flips++
    }
    assert.equal(b.correct, b.checks.filter(x => x.correct).length)
    totals[0] += a.correct
    totals[1] += b.correct
    if (a.correct === 4 && b.correct === 4) both++
    if (a.correct !== b.correct) {
      assert.equal(Math.abs(a.correct - b.correct), 2)
      assert.equal(Math.max(a.correct, b.correct), 4)
      if (a.correct === 4) onlyZero++
      else onlyOne++
    }
  }
  assert.deepEqual({ flips, onlyZero, onlyOne, both, totals },
    { flips: 48, onlyZero: 8, onlyOne: 8, both: 16, totals: [184,184] })
})

test('tie choice is a binary label, even if there is no fallback', () => {
  for (const value of ['0', '1', true, false, NaN, null, -1, 2]) {
    assert.throws(() => splitAt(21, value), RangeError)
  }
})

test('a correct fallback and an actual lookup stay distinguishable', () => {
  const perfect = splitAt(2)
  assert.deepEqual(perfect.checks.map(s => s.lookup), [true, true, false, false])
  assert.equal(perfect.correct, 4)
  assert.equal(splitAt(4).correct, 2)
  assert.equal(splitAt(15).correct, 0)
  assert.equal(splitAt(49).shared.length, 4)
})

test('bad split numbers fail and caller edits do not affect subsequent trials', () => {
  for (const n of [0, 71, '1', true, 1.2, NaN]) assert.throws(() => splitAt(n), RangeError)
  splitAt(1).train.pop()
  assert.deepEqual(splitAt(1).train, ['A1','A2','B1','B2'])
})
