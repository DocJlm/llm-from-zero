import assert from 'node:assert/strict'
import test from 'node:test'
import fs from 'node:fs'
import {intervalOptions,evidencePresets,decisionLedger,beliefLedger,revealBox,recordedBudget} from '../docs/.vitepress/theme/utils/seed-adaptive-lab.mjs'
test('original utility uses exact integer arithmetic including ties',()=>{
 assert.equal(decisionLedger(800,850,1).choice,'快速路径');assert.equal(decisionLedger(450,900,1).choice,'深入路径')
 assert.equal(decisionLedger(800,872,1).delta,0);assert.equal(decisionLedger(800,800,0).choice,'两者持平')
 assert.equal(decisionLedger(0,0,10).slowScore,-800);assert.throws(()=>decisionLedger(.8,850,1));assert.throws(()=>decisionLedger(1001,900,1))
})
test('all 84672 three-box public states match independent bounds conditions',()=>{
 let count=0
 for(const a of intervalOptions)for(const b of intervalOptions)for(const c of intervalOptions)for(let mask=0;mask<8;mask++)for(let T=0;T<=6;T++)for(let K=0;K<=6;K++){
  const intervals=[a,b,c],marked=[0,1,2].map(i=>Boolean(mask&(1<<i)))
  const L=a[0]+b[0]+c[0],U=a[1]+b[1]+c[1],LM=intervals.reduce((s,x,i)=>s+(marked[i]?x[0]:0),0),UM=intervals.reduce((s,x,i)=>s+(marked[i]?x[1]:0),0)
  const expected=U<=T&&LM>=K?'PASS':UM<K||L+Math.max(0,K-LM)>T?'FAIL':'UNRESOLVED'
  const r=beliefLedger(intervals,marked,T,K);assert.equal(r.status,expected);assert.equal(r.pass+r.fail,r.total);count++
 }
 assert.equal(count,84672)
})
test('identical public intervals require observation to separate opposite worlds',()=>{
 const a=evidencePresets.missing,b=evidencePresets.other
 assert.deepEqual(beliefLedger(a.intervals,a.marked,a.total,a.minimum),beliefLedger(b.intervals,b.marked,b.total,b.minimum))
 const ra=revealBox(a.intervals,a.world,[],2,1),rb=revealBox(b.intervals,b.world,[],2,1)
 assert.equal(beliefLedger(ra.intervals,a.marked,a.total,a.minimum).status,'FAIL')
 assert.equal(beliefLedger(rb.intervals,b.marked,b.total,b.minimum).status,'PASS')
 assert.equal(ra.remaining,0);assert.deepEqual(a.intervals[2],[0,2])
})
test('UI blocks exhausted/repeated queries and refuses incompatible worlds',()=>{
 const p=evidencePresets.missing
 assert.equal(revealBox(p.intervals,p.world,[],2,0).accepted,false)
 assert.equal(revealBox(p.intervals,p.world,[2],2,1).accepted,false)
 assert.throws(()=>revealBox(p.intervals,[2,2,2],[],0,1));assert.throws(()=>revealBox(p.intervals,p.world,[],true,1))
 assert.throws(()=>beliefLedger([[0,3],[0,1],[0,1]],[false,false,false],2,0))
})
test('recorded conditions preserve exact Lab159 aggregates and pair unknowns',()=>{
 const actual=JSON.parse(fs.readFileSync('labs/159-belief-query/references-v1/diagnostic/summary.json','utf8'))
 const data=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/seed-adaptive-observations.json','utf8'))
 assert.equal(data.conditions.length,24)
 for(const r of data.conditions){const source=actual.find(x=>x.name===r.name);for(const k of ['policy','denominator','verified_successes','truth_correct','script_tokens','charged_queries'])assert.deepEqual(r[k],source[k])}
 assert.equal(recordedBudget(data.conditions,'guess',6).truth_correct,40);assert.equal(recordedBudget(data.conditions,'guess',6).verified_successes,10)
 assert.equal(recordedBudget(data.conditions,'minimax',6,true,16).verified_successes,38)
 assert.throws(()=>recordedBudget(data.conditions,'ordered',6,true,16));assert.throws(()=>recordedBudget(data.conditions,'minimax',4))
 assert.equal(data.pairs.filter(x=>x.kind==='budget'&&x.answer_changed===null).length,4)
})
