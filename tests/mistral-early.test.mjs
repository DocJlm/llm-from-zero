import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {windowState,routeTop2,compareRoutes,defaultLogits} from '../docs/.vitepress/theme/utils/mistral-early.mjs'
const near=(a,b)=>assert(Math.abs(a-b)<1e-11,`${a} != ${b}`)
const reference=JSON.parse(fs.readFileSync(new URL('../research/mistral-early-formal-v1/arithmetic-reference.json',import.meta.url)))
test('all visible window settings match independent Python cell predicates and repeated graph expansion',()=>{
 assert.equal(reference.windows.length,512)
 for(const row of reference.windows){
  const r=windowState(row.q,row.window,row.layers,row.evidence)
  for(const k of ['direct','reachable','evidenceState'])assert.deepEqual(r[k],row[k])
  assert.deepEqual(r.slots.map(x=>x.position),row.slots)
  for(let p=0;p<16;p++)assert.equal(r.positions[p].state,p>row.q?'future':row.direct.includes(p)?'direct':row.reachable.includes(p)?'indirect':'outside')
 }
})
test('direct cache does not grow with depth, and W=1 never transmits from earlier positions',()=>{
 const a=windowState(15,4,1,9),b=windowState(15,4,2,9)
 assert.deepEqual(a.slots,b.slots);assert.equal(a.evidenceState,'outside');assert.equal(b.evidenceState,'indirect')
 assert.deepEqual(windowState(15,1,4,14).reachable,[15]);assert.equal(windowState(2,4,4,3).evidenceState,'future')
})
test('historical inclusive lower bound adds a position only away from the start',()=>{
 assert.deepEqual(windowState(5,3).direct,[3,4,5]);assert.deepEqual(windowState(5,3).historicalWrong,[2,3,4,5])
 assert.deepEqual(windowState(1,3).direct,windowState(1,3).historicalWrong)
 assert.deepEqual(windowState(6,3).slots.map(x=>x.position),[6,4,5])
})
test('selected softmax matches independent full-softmax-renormalized reference',()=>{
 assert.equal(reference.routes.length,76)
 for(const row of reference.routes){
  const r=routeTop2(row.logits);assert.deepEqual(r.selected,row.selected)
  for(const k of ['weights','output','wrongOutput'])r[k].forEach((x,i)=>near(x,row[k][i]))
  near(r.wrongMass,row.wrongMass);near(r.sum,1);assert(r.wrongMass<1)
 }
})
test('default route reproduces frozen Lab160 fixture and equal logits use the stated tie rule',()=>{
 const fixture=JSON.parse(fs.readFileSync(new URL('../labs/160-label-window/expected.json',import.meta.url))).mechanisms.groups.find(x=>x.name==='top2')
 const r=routeTop2();assert.deepEqual(r.selected,fixture.chosen)
 r.output.forEach((x,i)=>near(x,fixture.output[i]));near(r.wrongMass,fixture.wrong_mass)
 const tied=routeTop2(Array(8).fill(0));assert.deepEqual(tied.selected,[0,1]);near(tied.weights[0],.5);near(tied.wrongMass,.25)
 assert.deepEqual(defaultLogits,[3,1,-1,0,-2,2,-3,-4])
})
test('first-choice, intersection and set equality describe different adjacent routes',()=>{
 assert.deepEqual(compareRoutes([0,5],'reversed'),{next:[5,0],firstSame:false,overlap:true,sameSet:true})
 assert.deepEqual(compareRoutes([0,5],'sameFirst'),{next:[0,1],firstSame:true,overlap:true,sameSet:false})
 assert.deepEqual(compareRoutes([0,5],'sharedSecond'),{next:[1,0],firstSame:false,overlap:true,sameSet:false})
 assert.deepEqual(compareRoutes([0,5],'disjoint'),{next:[1,2],firstSame:false,overlap:false,sameSet:false})
})
test('enumerating random ordered pairs preserves all three denominator conventions',()=>{
 const pairs=[];for(let a=0;a<8;a++)for(let b=0;b<8;b++)if(a!==b)pairs.push([a,b])
 let first=0,overlap=0,same=0
 for(const a of pairs)for(const b of pairs){first+=a[0]===b[0];overlap+=a.some(x=>b.includes(x));same+=a.every(x=>b.includes(x))}
 near(first/3136,1/8);near(overlap/3136,13/28);near(same/3136,1/28)
})
test('out-of-range, non-finite, fractional and ambiguous inputs are rejected',()=>{
 for(const args of [[-1],[16],[0,0],[0,9],[0,2,0],[0,2,5],[0,2,2,16],[0,2.5],[NaN]])assert.throws(()=>windowState(...args),RangeError)
 for(const xs of [[],[...defaultLogits,0],defaultLogits.map(()=>NaN),defaultLogits.map(()=>Infinity),defaultLogits.map(()=>5)])assert.throws(()=>routeTop2(xs),RangeError)
 for(const [pair,s] of [[[0,0],'reversed'],[[0,8],'reversed'],[[0,1],'__proto__']])assert.throws(()=>compareRoutes(pair,s),RangeError)
})
