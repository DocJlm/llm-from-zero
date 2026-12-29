import { test } from 'node:test'
import assert from 'node:assert/strict'
import { inspectPrompt } from '../docs/.vitepress/theme/utils/prompt-capacity.mjs'

test('V2 under the measured template differs from the paper example',()=>{
  const full=inspectPrompt(2,false,false,64)
  assert.equal(full.bare,468)
  assert.equal(full.tokens,485)
  assert.equal(full.remaining,-37)
  assert.equal(inspectPrompt(2,false,false,24).remaining,3)
})
test('adding two messages can put input itself past the cap',()=>{
  assert.deepEqual(inspectPrompt(2,true,false,64),{count:4,bare:488,start:387,end:437,tokens:515,output:64,capacity:0,remaining:-67,overInput:3})
  assert.equal(inspectPrompt(2,true,true,64).capacity,1)
})
test('budget and location stay separate for all measured configurations',()=>{
  for (const v of [0,1,2]) for(const h of [false,true]) for(const t of [false,true]) for(const r of [24,64,128]){
    const x=inspectPrompt(v,h,t,r)
    assert.equal(x.remaining+x.tokens+r,512)
    assert.equal(x.end-x.start,50)
    assert.ok(x.tokens>x.end && x.start>=0)
    assert.equal(x.capacity-x.overInput,512-x.tokens)
  }
  assert.throws(()=>inspectPrompt(3,false,false,64),RangeError)
  assert.throws(()=>inspectPrompt(1,'0',false,64),RangeError)
  assert.throws(()=>inspectPrompt(1,true,true,0),RangeError)
})
