import test from 'node:test'
import assert from 'node:assert/strict'
import { repeatedDelivery, rubricDelivery } from '../docs/.vitepress/theme/utils/seed-delivery-lab.mjs'
test('same attempt mean can have different any/all task rates',()=>{
 assert.deepEqual(repeatedDelivery([[1,1,1],[1,1,1],[0,0,0]]),{tasks:3,slots:9,successes:6,any:2,all:2})
 assert.deepEqual(repeatedDelivery([[1,1,0],[1,0,1],[0,1,1]]),{tasks:3,slots:9,successes:6,any:3,all:0})
})
test('512 arrangements satisfy independently counted bounds',()=>{
 for(let mask=0;mask<512;mask++){
  const bits=Array.from({length:9},(_,i)=>(mask>>i)&1),r=repeatedDelivery([bits.slice(0,3),bits.slice(3,6),bits.slice(6)])
  const t=mask.toString(2).replaceAll('0','').length
  assert.equal(r.successes,t);assert.ok(r.all>=Math.max(0,t-6)&&r.all<=Math.floor(t/3));assert.ok(r.any>=Math.ceil(t/3)&&r.any<=Math.min(3,t))
 }
})
test('rubric weighting and inclusive thresholds are distinct',()=>{
 const rows=[[2,2],[0,8],[5,10],[19,20]],expected=new Map([[0,4],[30,3],[50,3],[70,2],[90,2],[95,2],[100,1]])
 for(const [t,n] of expected){const r=rubricDelivery(rows,t);assert.equal(r.qualified,n);assert.equal(r.pooled,.65);assert.equal(r.mean,.6125)}
})
test('invalid, empty and zero-denominator inputs are rejected',()=>{
 for(const rows of [[],[[]],[[1],[0,1]],[[true]],[[2]],[[NaN]]])assert.throws(()=>repeatedDelivery(rows))
 for(const rows of [[],[[0,0]],[[3,2]],[[true,2]],[[1.5,2]],[[1,Infinity]]])assert.throws(()=>rubricDelivery(rows,70))
 for(const t of [-1,101,NaN,70.5,true])assert.throws(()=>rubricDelivery([[1,2]],t))
})
