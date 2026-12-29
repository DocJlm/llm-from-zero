import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import test from 'node:test'
import { liveSlots } from '../docs/.vitepress/theme/utils/pipeline-live.mjs'
const table=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/pipeline-live.json',import.meta.url)))

test('时刻 12，阶段 0 已释放微批 0，开始保留微批 4',()=>{
  assert.deepEqual(liveSlots(table[1],11).stages[0].active,[0,1,2,3])
  assert.deepEqual(liveSlots(table[1],12).stages[0].active,[1,2,3,4])
  assert.equal(liveSlots(table[1],12).total,480)
  assert.equal(liveSlots(table[0],12).total,1280)
})
test('四张时间图的同点载荷与窗口终点',()=>{
  for(const [i,end] of [33,33,57,53].entries()){
    const totals=Array.from({length:end+1},(_,t)=>liveSlots(table[i],t).total)
    assert.equal(Math.max(...totals),i%2?480:1280)
    assert.equal(totals.at(-1),0)
    assert.throws(()=>liveSlots(table[i],end+1),RangeError)
  }
})
