import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {blockSelection,meanTeacher,conditionalTeacher,mergePartials} from '../docs/.vitepress/theme/utils/sparse-blocks.mjs'
const ref=JSON.parse(fs.readFileSync(new URL('../research/minimax-m3-formal-v1/arithmetic-reference.json',import.meta.url)))
const near=(a,b)=>assert.ok(Math.abs(a-b)<2e-12,`${a} versus${b}`)
test('block selection matches exhaustive optimal subsets with fixed current-block budget',()=>{
  for(const row of ref.blocks){const r=blockSelection(row.input);assert.deepEqual(r.selected,row.selected);assert.equal(r.visibleTokens,row.visibleTokens);assert.equal(r.futureSlots,row.futureSlots);assert.ok(r.selected.includes(r.current));assert.ok(r.selected.length<=row.input.topk)}
  assert.deepEqual(blockSelection().selected,[0,4]);assert.deepEqual(blockSelection({allowFuture:true}).selected,[4,5])
})
test('probability average andlogit average match independent odds reference',()=>{
  for(const row of ref.means){const r=meanTeacher(row.a,row.b);near(r.correct,row.correct);near(r.wrong,row.wrong)}
  near(meanTeacher(90,20).correct,.55);near(meanTeacher(90,20).wrong,.6)
})
test('per-head conditional normalization differs frommass-weighted normalization',()=>{
  for(const row of ref.conditional){const r=conditionalTeacher(row.a,row.b);near(r.correct,row.correct);near(r.wrong,row.wrong);r.heads.forEach(h=>near(h.reduce((a,b)=>a+b,0),1))}
  near(conditionalTeacher(90,30).correct,11/18);near(conditionalTeacher(90,30).wrong,.75)
})
test('LSE combine equals exact global softmax denominator over20 ratios',()=>{
  for(const row of ref.merges){const r=mergePartials(row.ratio);near(r.correct,row.correct);near(r.wrong,row.wrong);r.weights.forEach((v,i)=>near(v,row.weights[i]));near(r.weights[0]+r.weights[1],1)}
  near(mergePartials(9).correct,9);near(mergePartials(1).correct,5)
})
test('controls reject nonfinite,wrongtype andout-of-domain inputs',()=>{
  for(const v of [0,100,1.1,NaN,Infinity,'20',true]){assert.throws(()=>meanTeacher(v,20),RangeError);assert.throws(()=>conditionalTeacher(90,v),RangeError)}
  for(const v of [0,21,1.1,NaN,Infinity,'9',true])assert.throws(()=>mergePartials(v),RangeError)
  for(const bad of [{blockSize:1},{blockSize:'2'},{topk:4},{topk:0},{query:12},{query:-1},{group:2},{allowFuture:1}])assert.throws(()=>blockSelection(bad),RangeError)
})
