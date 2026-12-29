import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { frame, labels, meaning } from '../docs/.vitepress/theme/utils/control-ledger.mjs'

const records = JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/control-ledger.json',import.meta.url),'utf8'))
test('四条提议出现两次尝试，一次重放，一次真正执行',()=>{
  const r=records.S13
  assert.deepEqual(frame(r,0).counts.slice(0,5),[1,1,0,0,0])
  assert.deepEqual(frame(r,1).differences.slice(0,7),[1,0,0,0,0,0,1])
  assert.deepEqual(frame(r,2).differences.slice(0,7),[1,1,1,1,1,1,0])
  assert.deepEqual(frame(r,3).counts.slice(0,7),[4,2,1,1,1,1,1])
  assert.equal(frame(r,2).current.retry,frame(r,0).current.call)
  assert.equal(frame(r,3).end,true)
  assert.equal(r.task,true)
  assert.equal(records.S48.task,false)
})
test('丢包后原始记录仍在，状态不再推进',()=>{
  const r=records.S67
  assert.deepEqual(frame(r,0).counts.slice(0,5),[1,1,1,1,0])
  assert.equal(frame(r,0).end,true)
  assert.equal(frame(r,1).current.processed,false)
  assert.deepEqual(frame(r,1).differences,labels.map(()=>0))
  assert.equal(frame(records.S23,0).counts[0],0)
  assert.equal(frame(records.S24,0).counts[0],1)
  assert.equal(frame(records.S07,3).counts[7],3)
})
test('每一条都有解释，拒绝不合逻辑的计数',()=>{
  let total=0
  for(const r of Object.values(records))for (const [i,step] of r.steps.entries()) {
    assert.ok(meaning(step))
    assert.deepEqual(frame(r,i).current,step)
    total++
  }
  assert.equal(total,40)
  assert.throws(()=>frame(records.S12,-1))
  assert.throws(()=>frame(records.S12,3))
  const r=structuredClone(records.S12)
  r.steps[0].counts[4]=1
  assert.throws(()=>frame(r,0))
})
