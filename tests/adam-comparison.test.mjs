import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {compareUpdate} from '../docs/.vitepress/theme/utils/adam-comparison.mjs'

const records=JSON.parse(readFileSync('docs/.vitepress/theme/data/adam-control.json'))
for(const task of ['B1','B2']) test(task+' compares the complete saved values at the eighth update',()=>{
  const data=records[task]
  assert.equal(data.step,8)
  assert.equal(data.correct.step,data.reset_adam.step)
  const pre=compareUpdate(data,false), post=compareUpdate(data,true)
  assert.deepEqual(pre.map(v=>v.field),data.matching_fields)
  assert.ok(pre.every(v=>v.equal))
  assert.deepEqual(post.map(v=>v.field),['raw_sha256','ema_sha256','adam_sha256'])
  assert.ok(post.every(v=>!v.equal))
  assert.ok(data.max_raw_parameter_difference>0)
})
test('rounding and digest prefixes never decide equality',()=>{
  const data=structuredClone(records.B2)
  data.reset_adam.loss+=1e-10
  const a=data.correct.raw_sha256
  data.reset_adam.raw_sha256=a.slice(0,63)+(a.endsWith('0')?'1':'0')
  for(const v of [compareUpdate(data,false).find(v=>v.field==='loss'),compareUpdate(data,true)[0]]) {
    assert.equal(v.left,v.right)
    assert.equal(v.equal,false)
  }
  delete data.correct.raw_sha256
  assert.throws(()=>compareUpdate(data,true),TypeError)
})
