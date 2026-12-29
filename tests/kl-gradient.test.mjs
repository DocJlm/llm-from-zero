import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { klGradient } from '../docs/.vitepress/theme/utils/kl-gradient.mjs'

const { cases } = JSON.parse(readFileSync(new URL('../research/first-edition-review/part11d-goals-20261229-labs.json', import.meta.url)))
const near = (x, y) => assert.ok(Math.abs(x-y) < 1e-12)

test('1104 values and all 54 coordinates agree with autograd and the indicated frozen weights', () => {
  assert.equal(new Set(cases.map(r => [r.key,r.k,r.attached].join('/'))).size,18)
  for (const r of cases) {
    const out = klGradient(r.key,r.k,r.attached)
    near(out.kl,r.kl)
    near(out.mean,r.mean)
    assert.equal(out.sameGradient,r.sameGradient)
    assert.equal(out.sameValue,r.sameValue)
    assert.equal(out.rows.map(row=>row.token).join(''),'ABC')
    for (const [i,row] of out.rows.entries()) {
      near(row.result,r.gradient[i])
      near(row.target,r.target[i])
    }
    for (const field of ['result','target','direct','outer']) near(out.rows.reduce((s,x)=>s+x[field],0),0)
  }
})
test('a biased k2 value has the desired direct derivative at the sampling point', () => {
  for (const key of ['table','swap']) {
    assert.equal(klGradient(key,2,false).sameValue,false)
    assert.equal(klGradient(key,2,false).sameGradient,true)
    assert.equal(klGradient(key,2,true).sameGradient,false)
    for (const k of [1,3]) {
      assert.equal(klGradient(key,k,false).sameGradient,false)
      assert.equal(klGradient(key,k,true).sameGradient,true)
    }
  }
  for (const args of [['unknown',2,true],['table',0,false],['swap',1,'false']])
    assert.throws(() => klGradient(...args),RangeError)
})
