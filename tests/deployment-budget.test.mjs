import test from 'node:test'
import assert from 'node:assert/strict'
import { deploymentBudget } from '../docs/.vitepress/theme/utils/deployment-budget.mjs'

test('计入释放时的 237 个位置，不把 238 当成 KV 长度',()=>{
  assert.deepEqual(deploymentBudget(2048,1),{positions:237,perToken:114688,bytes:27181056,mib:25.921875,maximum:224})
})
test('保持位置数不变，只有填满容量的预算翻倍',()=>{
  for(const phase of [0,1,2]){
    const a=deploymentBudget(2048,phase),b=deploymentBudget(4096,phase)
    assert.equal(a.maximum*2,b.maximum)
    assert.equal(a.bytes*(phase===2?2:1),b.bytes)
    assert.equal(a.positions,[52,237,2048][phase])
  }
})
test('限于给定的容量、位置组合',()=>{
  for(const args of [[0,1],[2048,3],[4096,1.3]]) assert.throws(()=>deploymentBudget(...args),RangeError)
})
