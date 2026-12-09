import { test } from 'node:test'
import assert from 'node:assert/strict'
import { advance, resumeTrace, targets } from '../docs/.vitepress/theme/utils/resume-cursor.mjs'

test('the saved state has consumed only the first two targets', () => {
  const start = {weight:0, momentum:0, cursor:0, step:0}
  const saved = advance(start)
  assert.deepEqual(saved, {ids:[0,1], mean:4, gradient:-4, weight:2, momentum:-4, cursor:2, step:1})
  const next = advance(saved)
  assert.deepEqual(resumeTrace(false,false).rows,[next,advance(next)])
  assert.equal(start.cursor,0)
  assert.equal(saved.cursor,2)
})

test('resetting momentum and skipping a pair mask each other for one update only', () => {
  const rows = [
    [false,false,2,0,-2,3,-1,-2,4],
    [true,false,2,0,0,2,-2,-2,3],
    [false,true,4,-2,-4,4,4,2,3],
    [true,true,4,-2,-2,3,3,2,2]
  ]
  for (const [reset,skip,i,g,v,w,h,u,x] of rows) {
    const {start,rows:[a,b]} = resumeTrace(reset,skip)
    assert.deepEqual([start.weight,start.momentum,start.cursor],[2,reset ? 0 : -4,i])
    assert.deepEqual([a.ids,a.gradient,a.momentum,a.weight,a.cursor,a.step],[[i,i+1],g,v,w,i+2,2])
    assert.deepEqual([b.ids,b.gradient,b.momentum,b.weight,b.cursor,b.step],[[i+2,i+3],h,u,x,i+4,3])
    for (const [prior,now] of [[start,a],[a,b]]) {
      const grad = now.ids.reduce((s,id)=>s+(prior.weight-targets[id])/2,0)
      assert.equal(grad,now.gradient)
    }
  }
})

test('a short, misaligned or invalid input cannot silently form a batch', () => {
  const saved = resumeTrace(false,false).start
  for (const patch of [{cursor:8},{cursor:7},{cursor:1},{cursor:-2},{cursor:'2'},{cursor:2.5},
    {weight:NaN},{momentum:Infinity},{step:-1},{step:4}]) {
    assert.throws(()=>advance({...saved,...patch}),RangeError)
  }
  assert.throws(()=>advance(resumeTrace(false,true).rows[1]),RangeError)
})
