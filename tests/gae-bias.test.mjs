import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { gaeBias } from '../docs/.vitepress/theme/utils/gae-bias.mjs'
const proof = JSON.parse(readFileSync(new URL('../research/first-edition-review/part11c-goals-20261229-labs.json', import.meta.url)))
const { gaes, episodes } = proof.cases

test('1103 all 18 choices match the independently enumerated two-step returns', () => {
  assert.equal(new Set(gaes.map(t => [t.gamma,t.lam,t.critic].join('/'))).size, 18)
  for (const r of gaes) {
    const actual = gaeBias(r.gamma, r.lam, r.critic)
    for (const key of ['ea','eb','target','mean','variance','bias'])
      assert.ok(Math.abs(r[key] - actual[key]) < 1e-12, [r.critic,key])
    assert.ok(Math.abs(actual.mean - actual.target - actual.bias) < 1e-12)
  }
  for (const args of [[1,1,'other'],[0,1,'exact'],[1,0.5,'exact']])
    assert.throws(() => gaeBias(...args), RangeError)
})

test('smaller variance can coexist with a biased gradient', () => {
  const exact = gaeBias(0.9, 0.8, 'exact')
  const asymmetric = gaeBias(0.9, 0.8, 'asymmetric-error')
  assert.ok(asymmetric.variance < exact.variance)
  assert.ok(Math.abs(asymmetric.mean - exact.mean - 0.12) < 1e-12)
  assert.equal(gaeBias(0.9, 1, 'asymmetric-error').bias, 0)
  assert.equal(gaeBias(0.9, 0, 'common-child-error').bias, 0)
})

test('1103 recorded episode boundaries match both readers including budget and EOS failures', () => {
  const shown = JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/episode-stop.json', import.meta.url)))
  assert.deepEqual(episodes, shown)
  assert.equal(episodes.length, 18)
  for (const r of episodes) {
    const n = r.rule === 'past' ? r.cap + 1 : r.rule === 'limit' ? r.cap : Math.min(r.cap, 2)
    assert.equal(r.collected.score, 2 * n - 1)
    assert.equal(r.replay.score, Math.min(3, 2 * n - 1))
    assert.equal(r.same_next, r.separate || n <= 2)
    assert.equal(r.within_budget, n <= r.cap)
    assert.equal(r.exact_end, n === 2)
  }
})
