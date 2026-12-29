import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { sharedStep } from '../docs/.vitepress/theme/utils/shared-logits.mjs'

const { cases } = JSON.parse(readFileSync(new URL('../research/first-edition-review/part11b-goals-20261229-labs.json', import.meta.url)))
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-14, [a, b].join(' vs '))

test('1102 all shared softmax steps match the fraction and autograd check', () => {
  assert.equal(new Set(cases.map(r => [r.start, r.chosen, r.reward].join('/'))).size, 27)
  for (const r of cases) {
    const out = sharedStep(r.start, r.chosen, r.reward)
    near(out.w, r.old)
    near(out.next, r.new)
    near(out.score, r.score)
    near(out.direction, r.reward * r.score)
    assert.equal(out.rows.map(v => v.token).join(''), 'ABC')
    for (const [i, row] of out.rows.entries()) {
      near(row.term, r.terms[i])
      near(row.z, [1,2,0][i] * r.old)
      near(row.afterZ, [1,2,0][i] * r.new)
      near(row.p, r.before[i])
      near(row.afterP, r.after[i])
    }
  }
})

test('A gains probability despite its lower logit, C can gain without changing its logit', () => {
  const [a, b] = sharedStep(1, 'A', 3).rows
  assert.ok(a.afterZ < a.z && a.afterP > a.p)
  near(b.afterZ - b.z, 2 * (a.afterZ - a.z))
  const c = sharedStep(1, 'C', 3).rows[2]
  assert.ok(c.z === 0 && c.afterZ === 0 && c.afterP > c.p)
  assert.equal(sharedStep(0, 'A', 3).next, 0)
  for (const args of [[1,'D',3],[1,'C',1],[2,'A',3],[1,'AB',3]])
    assert.throws(() => sharedStep(...args), RangeError)
})
