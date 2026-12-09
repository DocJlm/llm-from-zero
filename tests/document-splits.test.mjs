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
