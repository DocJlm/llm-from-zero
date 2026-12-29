import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { policyChecks } from '../docs/.vitepress/theme/utils/ppo-checks.mjs'

const { cases } = JSON.parse(readFileSync(new URL('../research/first-edition-review/part11e-goals-20261229-labs.json', import.meta.url)))

test('1105 the final pre-step check and the following parameter state stay separate', () => {
  assert.equal(new Set(cases.stops.map(s => s.size + '/' + s.target)).size,9)
  for (const r of cases.stops) {
    const out = policyChecks(r.size,r.target)
    assert.equal(out.stopIter,r.index)
    assert.equal(out.steps,r.updates)
    assert.equal(out.finalP,r.p)
    assert.equal(out.clipFraction,r.clip)
    assert.ok(Math.abs(out.finalKL-r.final) < 1e-12)
    assert.ok(Math.abs(out.loggedKL-r.logged) < 1e-12)
    assert.equal(out.checks.length,r.trace.length)
    for(const [i,p,value,ok] of r.trace) {
      const item = out.checks[i]
      assert.equal(item.i,i)
      assert.ok(Math.abs(item.value-value) < 1e-10)
      assert.equal(item.p,p)
      assert.equal(item.proceed,ok)
    }
  }
})

test('identical StopIter 2 can describe two or three accepted policy steps', () => {
  const a = policyChecks(3,.01), b = policyChecks(3,.03)
  assert.equal(a.stopIter,b.stopIter)
  assert.equal(a.stopIter,2)
  assert.equal(a.loggedKL,b.loggedKL)
  assert.equal(a.steps,2)
  assert.equal(b.steps,3)
  assert.equal(a.loggedKL,a.finalKL)
  assert.ok(b.loggedKL < b.threshold && b.finalKL > b.threshold)
  assert.throws(() => policyChecks(0,.03),RangeError)
  assert.throws(() => policyChecks(1,.3),RangeError)
})
