import test from 'node:test'
import assert from 'node:assert/strict'
import { calibratedLoss } from '../docs/.vitepress/theme/utils/calibration-loss.mjs'

test('固定同号校准，换一条检验输入，结论翻转',()=>{
  assert.deepEqual(calibratedLoss(0,0).paths.map(p=>p.loss),[0.1,0.01,0.05])
  assert.deepEqual(calibratedLoss(0,1).paths.map(p=>p.loss),[0.02,0.05,0.17])
})
test('权重只跟校准组走，逐项舍入只看原权重',()=>{
  for (let c=0;c<3;c++) for(let j=0;j<3;j++){
    const {paths,adjusted}=calibratedLoss(c,j)
    assert.equal(adjusted,[.2,.4,.3][c])
    assert.deepEqual(paths[0].weights,[.5,.5])
    assert.deepEqual(paths[2].weights,[.5,c===0?0:.5])
    if(c===j)assert.ok(paths[1].loss<=Math.min(paths[0].loss,paths[2].loss))
  }
})
test('只接受三组已给出的输入',()=>{
  for (const args of [[3,1],[0,-1],[1,1.5],[null,0]]) assert.throws(()=>calibratedLoss(...args),RangeError)
})
