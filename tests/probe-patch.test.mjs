import {test} from 'node:test'
import assert from 'node:assert/strict'
import {patchState} from '../docs/.vitepress/theme/utils/probe-patch.mjs'

test('a score can return before the whole state returns',()=>{
  const r=patchState([1,1,-1])
  assert.equal(r.recovery,'1')
  assert.ok(r.natural && !r.reference)
  assert.equal(r.leader,'A')
  assert.equal(patchState([1,-1,-1]).recovery,'2/3')
  assert.equal(patchState([-1,1,-1]).leader,'B')
})
test('only four of 27 states can be produced by input pairs',()=>{
  const records=[]
  for(const a of [-1,0,1]) for(const b of [-1,0,1]) for(const c of [-1,0,1]) records.push(patchState([a,b,c]))
  assert.equal(records.filter(r=>r.natural).length,4)
  assert.equal(records.filter(r=>r.leader==='平局').length,3)
  assert.equal(records.filter(r=>r.reference).length,1)
  assert.equal(new Set(records.map(r=>r.delta)).size,7)
})
test('refuse silent rounding or clipping',()=>{
  for(const h of [[0,1],[1,1,2],[1,,0],[.5,1,0],null]) assert.throws(()=>patchState(h),RangeError)
})
