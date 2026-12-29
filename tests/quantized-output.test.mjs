import test from 'node:test'
import assert from 'node:assert/strict'
import { compareOutputs } from '../docs/.vitepress/theme/utils/quantized-output.mjs'

test('八个近似权重按第 77 号实验的整数码解码', () => {
  const [a,b]=compareOutputs(0,0).paths
  assert.deepEqual(a.codes,[0,0,-1,1])
  assert.deepEqual(b.codes,[2,4,-5,7])
  assert.deepEqual([a.output,b.output],['0','8/7'])
  assert.deepEqual(a.terms,[-7,-14,-11,4])
  for(const i of [0,1,2]) {
    const [x,y]=compareOutputs(i,1).paths
    assert.deepEqual(x,y)
    assert.deepEqual(x.codes,[2,-4,5,-7])
  }
})
test('误差相消的位置随输入变化，新增反例的第二行也要核', () => {
  assert.equal(compareOutputs(1,0).paths[1].error,'0')
  const {original,paths}=compareOutputs(2,0)
  assert.equal(original,'8')
  assert.deepEqual(paths.map(x=>x.output),['8','57/7'])
  assert.deepEqual(compareOutputs(2,1).paths.map(x=>x.output),['-56','-56'])
})
test('不解释题设之外的行和输入',()=>{
  for (const args of [[-1,0],[3,0],[0,2],['1',0]]) assert.throws(()=>compareOutputs(...args),RangeError)
})
