import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reviewSheet } from '../docs/.vitepress/theme/utils/paper-review.mjs'

test('a missing grade changes only the eligible delivery bounds', () => {
  for (const q of [0,1,2]) {
    const initial = reviewSheet(q,0)
    const delayed = reviewSheet(q,1)
    assert.equal(initial.graded,12-Number(q===2))
    assert.equal(delayed.graded,initial.graded-1)
    assert.deepEqual(initial.accepted,delayed.accepted)
    assert.equal(initial.high-initial.low,Number(q===2))
    assert.equal(delayed.delivery,initial.delivery)
    assert.equal(initial.low,q===0 ? 3 : 2)
  }
})
test('reviewing an answer again never changes the stored initial score', () => {
  assert.deepEqual(reviewSheet(2,1).open,['Q06','E12'])
  assert.deepEqual(reviewSheet(1,1).accepted,['Q05','E11'])
  assert.deepEqual(reviewSheet(0,0).accepted,['Q05','Q06','E11'])
  for (const x of [null, false, '0', 2.1, NaN, -1]) {
    assert.throws(()=>reviewSheet(x,0),RangeError)
    assert.throws(()=>reviewSheet(0,x),RangeError)
  }
})
