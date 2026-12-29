import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { compareWindow } from '../docs/.vitepress/theme/utils/window-loss.mjs'
const {training}=JSON.parse(readFileSync('research/first-edition-review/part16-instruction-record/lesson-observations.json','utf8'))
test('同序八条逐行相减，两处历史各增加 16 个位置',()=>{
  const a=compareWindow(training,'last_assistant',1)
  const b=compareWindow(training,'all_assistant',1)
  assert.deepEqual([a.targets,b.targets,b.extra],[58,90,32])
  assert.deepEqual(b.rows.filter(r=>r.extra).map(r=>[r.id,r.extra]),[['G04-R3',16],['G01-R3',16]])
  assert.equal(a.tokenMean.toFixed(5),'5.55775')
  assert.equal(a.recordMean.toFixed(5),'5.56262')
})
test('按抽取顺序保留重复记录，累计两组全部更新',()=>{
  for(const [key,expected] of [['last_assistant',1593],['all_assistant',1873]]){
    const steps=Array.from({length:20},(_,j)=>compareWindow(training,key,j+1))
    assert.equal(steps.reduce((s,w)=>s+w.rows.length,0),160)
    assert.equal(steps.reduce((s,w)=>s+w.targets,0),expected)
    assert.equal(steps.reduce((s,w)=>s+w.extra,0),280)
  }
})
test('拒绝比较错位、缺步或零目标的窗口',()=>{
  assert.throws(()=>compareWindow(training,'last_assistant',21),/unpaired/)
  const x=structuredClone(training)
  x.all_assistant.windows[0].microbatches.reverse()
  assert.throws(()=>compareWindow(x,'all_assistant',1),/unpaired/)
  x.all_assistant.windows[1].microbatches[0].tokens=0
  assert.throws(()=>compareWindow(x,'last_assistant',2),/unpaired/)
})
