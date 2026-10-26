import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { flowSchedule, maskEdge, maskGrid, maskSlots, visionBudget } from '../docs/.vitepress/theme/utils/seed-vision.mjs'
const oracle = JSON.parse(fs.readFileSync(new URL('../labs/113-unified-multimodal/seed-vision-v1/reference-run/results.json', import.meta.url)))

test('648 frame-budget and event cases agree with independently enumerated Python time samples', () => {
  assert.equal(oracle.budgets.length,648)
  for(const row of oracle.budgets) assert.deepEqual(visionBudget(row.params),row.result,row.id)
})
test('event hit, frame budget and full planned sampling are separate questions', () => {
  for(const fps of [1,2,5])assert.deepEqual(visionBudget({fps}).hitTimesMs,[])
  assert.deepEqual(visionBudget({fps:5,phaseMs:100}).hitTimesMs,[300])
  assert.deepEqual(visionBudget({fps:5,phaseMs:160}).hitTimesMs,[],'right endpoint360 excluded')
  assert.deepEqual(visionBudget({fps:5,phaseMs:80}).hitTimesMs,[280],'left endpoint included')
  assert.equal(visionBudget({frameTokens:128,overhead:4}).maximumFrames,620)
  assert.equal(visionBudget({frameTokens:128}).maximumFrames,640)
  const empty=visionBudget({budget:1});assert.equal(empty.keptFrames,0);assert.equal(empty.lastKeptTimeMs,null);assert.deepEqual(empty.firstSecond,[])
})
test('four full matrices match paper transcription and cross-document zeros', () => {
  assert.equal(oracle.masks.length,4)
  for(const row of oracle.masks){
    assert.deepEqual(maskGrid(row.mode,row.same_document),row.result,row.id)
    assert.equal(maskSlots(row.mode).length,14)
    for(let q=0;q<14;q++)for(let k=0;k<14;k++)assert.equal(maskEdge(row.mode,q,k,row.same_document).allowed,Boolean(row.result[q][k]))
  }
  assert.equal(maskEdge('image',12,4).allowed,false)
  assert.equal(maskEdge('video',12,4).allowed,true)
  assert.equal(maskEdge('image',3,5).allowed,false,'current noise cannot read its clean target')
})
test('48 schedules and1908 points agree with Fraction-based reference', () => {
  assert.equal(oracle.schedules.length,48)
  let count=0
  for(const row of oracle.schedules){
    assert.deepEqual(flowSchedule(row.params.points,row.params.shift,row.params.lowerPercent),row.result,row.id)
    count+=row.result.rows.length
  }
  assert.equal(count,1908)
  assert.equal(flowSchedule(50,1,40).guidedUpdates,30)
  assert.equal(flowSchedule(50,3,40).guidedUpdates,41)
  assert.equal(flowSchedule(50,3,40).twoConditionForwards,131)
  assert.equal(flowSchedule(5,1,50).guidedUpdates,2,'lower boundary is open')
})
test('invalid types, modes, indices and physical ranges are rejected before computing', () => {
  for(const params of [{fps:true},{fps:4},{frameTokens:1},{overhead:-1},{seconds:0},{seconds:1.5},{phaseMs:500},{eventDurationMs:0},{eventStartMs:999},{budget:0}])assert.throws(()=>visionBudget(params),RangeError)
  for(const value of [-1,14,.5,NaN,Infinity,true,'2']){
    assert.throws(()=>maskEdge('image',value,0),RangeError)
    assert.throws(()=>maskEdge('image',0,value),RangeError)
  }
  assert.throws(()=>maskGrid('__proto__'),RangeError);assert.throws(()=>maskGrid('image','true'),RangeError)
  for(const args of [[1,3,40],[50,0,40],[50,3,100],[true,3,40],[50,1.5,40],[50,3,NaN]])assert.throws(()=>flowSchedule(...args),RangeError)
})
