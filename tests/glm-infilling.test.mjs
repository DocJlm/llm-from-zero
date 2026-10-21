import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {buildLayout,attentionMask,visibleKeys,influencePath,flowExperiment} from '../docs/.vitepress/theme/utils/glm-infilling.mjs'
const example=JSON.parse(fs.readFileSync(new URL('../labs/126-glm-blank-infilling/case-v1.json',import.meta.url)))
const baseline=JSON.parse(fs.readFileSync(new URL('../labs/126-glm-blank-infilling/results/cpu-v2/report.json',import.meta.url)))
test('GLM: both orders match saved Python arrays and canonical mask',()=>{
  for(const r of baseline.all_orders){const x=buildLayout(example,r.order)
    for(const [a,b] of [['inputs','inputs'],['targets','targets'],['position1','position_1'],['position2','position_2'],['edges','visible_edges']])assert.deepEqual(x[a],r[b])
    assert.deepEqual(x.lossMask,baseline.layout.loss_mask);assert.deepEqual(x.mask,baseline.layout.allow_attention)
  }
  assert.deepEqual([buildLayout(example).sourceLength,buildLayout(example).targetCount],[5,5])
})
test('GLM: two-layer leak and shortest signal direction agree with exact arithmetic',()=>{
  const x=buildLayout(example),f=baseline.information_flow
  for(const wrong of [false,true])for(const layers of [1,2]){
    const r=flowExperiment(x,wrong,layers)
    assert.equal(r.value.text,f[`uniform_average_${wrong?'wrong':'correct'}_${layers===1?'one_layer':'two_layers'}`].exact)
    assert.deepEqual(r.directVisible,[0,1,2,3,4,5]);assert.equal(r.edges,wrong?90:65)
    assert.deepEqual(r.path,wrong&&layers===2?[6,0,5]:null)
  }
  assert.deepEqual(influencePath(x.mask,5,5,0),[5])
})
test('GLM: 120 single-span layouts have no indirect future path and closed-form edge counts',()=>{
  let checked=0
  for(let n=1;n<=8;n++)for(let start=0;start<n;start++)for(let end=start+1;end<=n;end++){
    const x=buildLayout({tokens:Array.from({length:n},(_,i)=>String(i)),spans:[[start,end]],generation_order:[0]}),a=x.sourceLength,b=x.targetCount
    assert.equal(x.edges,a*a+a*b+b*(b+1)/2)
    for(let i=a;i<x.inputLength;i++)for(let j=i+1;j<x.inputLength;j++)assert.equal(influencePath(x.mask,i,j,2),null)
    checked++
  }
  assert.equal(checked,120)
})
test('GLM: equal corrupted source does not reveal hidden length in its first positions',()=>{
  const short=buildLayout(example),long=buildLayout({...example,tokens:['小雨','把','红色','皮球','放进','箱子','里'],spans:[[2,4],[5,7]]})
  assert.deepEqual(short.source,long.source);assert.deepEqual(short.position1.slice(0,5),long.position1.slice(0,5))
  assert.equal(long.inputLength,11);assert.equal(flowExperiment(long,true).value.text,'5/66')
  assert.equal(flowExperiment(long,false).value.text,'0')
})
test('GLM: construction and wrong-prefix contrast leave source input and canonical mask unchanged',()=>{
  const before=JSON.stringify(example),x=buildLayout(example),mask=JSON.stringify(x.mask)
  const altered=attentionMask(x,true);altered[5][9]=true
  flowExperiment(x,true);buildLayout(example,[0,1])
  assert.equal(JSON.stringify(example),before);assert.equal(JSON.stringify(x.mask),mask)
  assert.throws(()=>visibleKeys(x.mask,10),RangeError);assert.throws(()=>flowExperiment(x,false,3),RangeError)
})
test('GLM: reject ambiguous spans, symbols and permutations',()=>{
  for(const change of [{tokens:[]},{tokens:['<mask>']},{spans:[[2,2]]},{spans:[[2,4],[3,5]]},{spans:[[4,6],[2,3]]},{spans:[[0,7]]},{spans:[[0.5,2]]},{generation_order:[1,1]},{generation_order:[0]}])assert.throws(()=>buildLayout({...example,...change}),RangeError)
})
