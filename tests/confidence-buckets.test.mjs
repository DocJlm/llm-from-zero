import { test } from 'node:test'
import assert from 'node:assert/strict'
import { buckets, answers, accept } from '../docs/.vitepress/theme/utils/confidence-buckets.mjs'

test('plot at observed means, not interval midpoints', () => {
  const {rows,ece}=buckets(2)
  assert.deepEqual(rows.map(b=>[b.n,b.p,b.rate]),[[4,.275,.5],[4,.725,.75]])
  assert.equal(ece,.125)
  assert.equal(buckets(4).ece,.175)
})
test('empty buckets have no observed rate', () => {
  const bins=buckets(10)
  assert.equal(bins.rows.filter(b=>b.p===null&&b.rate===null).length,4)
  assert.equal(bins.ece,.2)
  assert.equal(bins.rows[9].span,'[0.9, 1]')
  assert.throws(()=>buckets(0),RangeError)
})
test('the two tied answers move together', () => {
  for (const strict of [false,true]) {
    const kept=answers.filter(([p])=>accept(p,4,strict))
    assert.deepEqual([kept.length,kept.filter(([,y])=>!y).length],strict?[4,1]:[6,2])
    assert.equal(answers.filter(([p])=>accept(p,10,strict)).length,0)
  }
  assert.throws(()=>accept(4,4,null),RangeError)
})
