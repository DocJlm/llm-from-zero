import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { rewardScores, netPreference, imageCost, imageQuality } from '../docs/.vitepress/theme/utils/seed-image.mjs'

test('same raw probabilities reverse ranking when conditionalized', () => {
  assert.deepEqual(rewardScores([40,10,50],[60,30,10]), { scores:[.4,.6],winner:'B' })
  assert.deepEqual(rewardScores([40,10,50],[60,30,10],'binary'), { scores:[.8,2/3],winner:'A' })
  for(let yes=0;yes<=90;yes++) {
    assert.equal(rewardScores([yes,10,90-yes],[60,30,10],'raw').winner,yes===60?'tie':yes>60?'A':'B')
    assert.equal(rewardScores([yes,10,90-yes],[60,30,10],'binary').winner,yes===20?'tie':yes>20?'A':'B')
  }
})
test('zero judgment mass is distinct from zero raw yes probability', () => {
  assert.deepEqual(rewardScores([0,0,100],[0,0,100],'binary'),{scores:[null,null],winner:'unavailable'})
  assert.deepEqual(rewardScores([0,0,100],[0,0,100]),{scores:[0,0],winner:'tie'})
  assert.equal(rewardScores([0,100,0],[60,30,10],'binary').scores[0],0)
})
test('invalid probability or mode inputs are refused', () => {
  for(const x of [NaN,Infinity,-1,101,'40',true]) assert.throws(()=>rewardScores([x,10,50],[60,30,10]),RangeError)
  for(const a of [[],[40,10],[40,10,51],null]) assert.throws(()=>rewardScores(a,[60,30,10]),RangeError)
  assert.throws(()=>rewardScores([40,10,50],[60,30,10],'unknown'),RangeError)
})
test('GSB retains ties and distinguishes no comparisons', () => {
  assert.deepEqual(netPreference(0,0,0),{total:0,net:null,win:null,tie:null})
  assert.equal(netPreference(49,51,0).net,.49);assert.equal(netPreference(74,1,25).net,.49)
  assert.notEqual(netPreference(49,51,0).win,netPreference(74,1,25).win)
  let matches=0
  for(let g=0;g<=100;g++)for(let b=0;b<=100-g;b++) {
    const result=netPreference(g,100-g-b,b)
    assert.equal(result.total,100);assert.ok(Math.abs(result.net-(result.win-b/100))<1e-12)
    if(result.net===.49)matches++
  }
  assert.equal(matches,26)
  for(const x of [-1,.5,NaN,Infinity,'1',true,1001])assert.throws(()=>netPreference(x,0,0),RangeError)
})
test('cost ratio includes fixed overhead over all interface presets', () => {
  for(const before of [100,132])for(const after of [1,6])for(let c=1;c<=10;c++)for(let a=0;a<=200;a+=10) {
    const x=imageCost(before,after,c,a)
    assert.equal(x.oldCost-x.newCost,(before-after)*c)
    assert.ok(x.requestRatio<=x.callRatio)
    assert.ok(a===0?x.requestRatio===x.callRatio:x.requestRatio<x.callRatio)
  }
  assert.equal(imageCost(100,6,1,20).requestRatio,120/26)
  assert.equal(imageCost(132,6,1,0).requestRatio,22)
})
test('cost rejects zero call cost, nonfinite, fractional counts and invalid presets', () => {
  for(const args of [[0,6,1,0],[100,.5,1,0],[100,6,0,0],[100,6,1,-1],[100,6,NaN,0],[100,6,1,Infinity],[100,'6',1,0]])assert.throws(()=>imageCost(...args),RangeError)
  assert.throws(()=>imageQuality('invalid',6),RangeError);assert.throws(()=>imageQuality('generation',2),RangeError)
})
test('all displayed quality values agree with the independently transcribed original tables', () => {
  const source=JSON.parse(readFileSync(new URL('../research/seed-image-support-v1/numeric-fixtures.json',import.meta.url),'utf8')).hyper_bagel
  for(const [task,key,base] of [['generation','geneval','reproduced_100NFE'],['editing','gedit','reproduced_132NFE']])for(const calls of [1,6]) {
    const table=imageQuality(task,calls),values=source[key][calls===6?'six':'one']
    assert.deepEqual(table.rows.map(x=>x.baseline),source[key][base])
    assert.deepEqual(table.rows.map(x=>x.current),values)
  }
  const table=imageQuality('generation',6)
  assert.deepEqual(table.rows.filter(x=>x.change<0).map(x=>x.label),['两对象','颜色','位置'])
  assert.ok(table.rows.at(-1).change>0)
})
