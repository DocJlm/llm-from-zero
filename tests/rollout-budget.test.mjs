import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { rolloutBudget } from '../docs/.vitepress/theme/utils/rollout-budget.mjs'

const { cases } = JSON.parse(readFileSync(new URL('../research/first-edition-review/part11h-goals-20261229-labs.json', import.meta.url)))
test('按第 1 至 24 次真实更新的顺序切分，待处理的回答不重复计入采样', () => {
  assert.equal(cases.length, 25)
  for (const [step, finished, pending, cursor, left, newAnswers] of cases) {
    const r = rolloutBudget(step)
    assert.deepEqual([r.finished, r.pending ?? 0, r.cursor, r.left, r.newAnswers],
      [finished, pending, cursor, left, newAnswers])
    assert.equal(r.batches.filter(n => n === 0).length * 16, newAnswers)
    assert.equal(r.batches.reduce((a, b) => a + b), step)
    assert.equal(r.batches.indexOf(1) + 1, pending)
    assert.equal(r.batches.filter(n => n === 2).length, finished)
  }
})

test('输入必须落在完整的更新边界上', () => {
  for (const step of [-1, 8.5, 25, null, '9']) assert.throws(() => rolloutBudget(step), RangeError)
})
