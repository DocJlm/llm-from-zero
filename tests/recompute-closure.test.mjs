import test from 'node:test'
import assert from 'node:assert/strict'
import { replayClosure } from '../docs/.vitepress/theme/utils/recompute-closure.mjs'

test('同样的输出和元数据不能证明闭包重建正确', () => {
  for (const [c,u,grad,independent] of [[2,3,12,12],[3,4.5,18,27],[-2,-3,-12,12]]) {
    const all = replayClosure(c,false)
    assert.deepEqual(all,{original:3,output:9,rebuilt:u,tail:u*u,upstream:2*u,
      gradient:grad,reference:12,independent})
    assert.deepEqual(replayClosure(c,true),{...all,tail:null})
  }
})
test('限定于已核验的系数与布尔开关', () => {
  assert.throws(()=>replayClosure(0,true),RangeError)
  assert.throws(()=>replayClosure(2,'false'),RangeError)
})
