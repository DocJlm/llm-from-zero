import {test} from 'node:test'
import assert from 'node:assert/strict'
import {aggregate,bands,rows,presets} from '../docs/.vitepress/theme/utils/ruler-averages.mjs'

test('Table 6 equal weights and two distinct constructive examples',()=>{
  assert.equal(bands.length,4)
  assert.deepEqual(rows.map(r=>r.printed),[817,720,730,767])
  const [equal,a,b]=presets.map(p=>aggregate(p.weights))
  assert.deepEqual(equal.results.map(r=>r.tenth),[817,713,722,765])
  assert.deepEqual([equal.matches,a.matches,b.matches],[1,4,4])
  assert.notDeepEqual(presets[1].weights,presets[2].weights)
  assert.deepEqual([equal,a,b].map(x=>x.results.at(-1).sum),[30590,30680,30680])
  assert.notEqual(a.results[2].sum,b.results[2].sum)
})

test('Positive integer weights with sum 40 reproduce all printed averages in five strict cases',()=>{
  const fits=[]
  for(let a=1;a<=24;a++)for(let b=1;b<=24;b++)for(let c=1;c<=24;c++){
    const d=40-a-b-c
    if(d<1||d>24)continue
    const weights=[a,b,c,d]
    const scores=aggregate(weights)
    const exact=rows.map(r=>r.values.reduce((s,x,i)=>s+BigInt(x)*BigInt(weights[i]),0n))
    const inside=exact.every((x,i)=>x>40n*BigInt(rows[i].printed)-20n&&x<40n*BigInt(rows[i].printed)+20n)
    assert.deepEqual(scores.results.map(r=>r.tenth),exact.map(x=>Number((x+20n)/40n)))
    if(inside)fits.push(weights)
  }
  assert.deepEqual(fits,[[13,12,8,7],[15,11,6,8],[17,10,4,9],[18,9,3,10],[20,8,1,11]])
})

test('Single band, rescaling, ties and no denominator',()=>{
  for(let i=0;i<4;i++){
    const weights=bands.map((_,j)=>Number(i===j))
    assert.deepEqual(aggregate(weights).results.map(r=>r.tenth),rows.map(r=>r.values[i]))
  }
  assert.deepEqual(aggregate([0,0,0,0]),{total:0,results:[],matches:null})
  assert.deepEqual(aggregate([1,1,1,1]).results.map(r=>r.tenth),aggregate([24,24,24,24]).results.map(r=>r.tenth))
  assert.equal(aggregate([1,0,1,0]).results[0].tenth,833)
  for(const bad of [null,[1,2,3],[0,0,,0],['1',2,3,4],[-1,0,0,0],[0,25,0,0],[NaN,0,0,0],[2,1,1,2.5]])
    assert.throws(()=>aggregate(bad),RangeError)
})
