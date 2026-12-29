import { test } from 'node:test'
import assert from 'node:assert/strict'
import { fragments, overlapWithQuestion as check } from '../docs/.vitepress/theme/utils/reference-overlap.mjs'

test('an unchanged exercise can look different under a different matching width', () => {
  for (const n of [3,8,23]) {
    assert.deepEqual(check(n,'r16').hits,['r15'])
    assert.equal(check(n,'r16').grams.length,0)
    assert.equal(check(n,'r16').related,true)
  }
  assert.deepEqual(check(2,'r16').grams,['个数','元素','行三'])
  assert.equal(check(8,'r15').grams.length,16)
})
test('a shared fragment may be a false alarm', () => {
  assert.deepEqual(check(2,'r07').grams,['全部'])
  assert.deepEqual(check(2,'r22').grams,['元素'])
  assert.equal(check(2,'r22').related,false)
  assert.deepEqual(check(2,'r08').hits,['r07','r08','r15','r16','r22'])
})
test('count code points in this exercise, normalize and deduplicate', () => {
  assert.deepEqual([...fragments('𠀀 a 𠀀 a',2)],['𠀀a','a𠀀'])
  assert.deepEqual([...fragments('e\u0301é',1)],['é'])
  assert.throws(()=>check(1,'r15'),RangeError)
  assert.throws(()=>check(2,'constructor'),RangeError)
  assert.throws(()=>fragments('abc',0),RangeError)
})
