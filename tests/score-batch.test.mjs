import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { scoreBatch } from '../docs/.vitepress/theme/utils/score-batch.mjs'

const proof = JSON.parse(readFileSync(new URL('../research/first-edition-review/part11-start-20261229.json', import.meta.url)))
function number(fraction) {
  const [n, d = 1] = fraction.split('/').map(Number)
  return n / d
}

test('1101 four draws use one old policy and one logit update for each of the 16 batches', () => {
  assert.equal(new Set(proof.batches.map(b => b.actions)).size, 16)
  let sum = 0, negative = 0, expected = 0
  const byCount = Array(5).fill(0)
  for (const { actions, probability, meanDirection, nextA } of proof.batches) {
    const { rows, numerator, mean, updated } = scoreBatch(actions)
    assert.equal(rows.map(r => r.action).join(''), actions)
    for (const row of rows) {
      assert.equal(row.reward, row.action === 'A' ? 3 : 1)
      assert.equal(row.direction, row.action === 'A' ? 2.25 : -0.25)
    }
    const n = actions.split('A').length - 1
    assert.equal(numerator / 256, number(probability))
    assert.equal(mean, number(meanDirection))
    assert.ok(Math.abs(updated - nextA) < 1e-14)
    assert.equal(updated < 0.25, actions === 'BBBB')
    byCount[n] += numerator
    sum += numerator
    expected += numerator * mean
    if (mean < 0) negative += numerator
  }
  assert.deepEqual(byCount, [81,108,54,12,1])
  assert.deepEqual([sum, negative, expected / sum], [256,81,3/8])
})

test('1101 typed choices must be exactly four valid actions', () => {
  for (const invalid of ['A','BBBBB','bAAA','AA B','ABCD', [], null, undefined])
    assert.throws(() => scoreBatch(invalid), TypeError)
})
