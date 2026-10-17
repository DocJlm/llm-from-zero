import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import crypto from 'node:crypto'
import { representationSize,collision,latentScale,crossAttention,guidanceMix,twoStageCost,teachingRecord } from '../docs/.vitepress/theme/utils/latent-image.mjs'
const saved=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/latent-image-examples.json','utf8'))
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-10,`${a} != ${b}`)
const cost=input=>twoStageCost({...input,parameters:saved.parameters})

test('declared parameters and source identities match unchanged saved evidence',()=>{
  for(const s of saved.sources){const b=fs.readFileSync(s.path);assert.equal(b.length,s.bytes);assert.equal(crypto.createHash('sha256').update(b).digest('hex'),s.sha256)}
  const layout=JSON.parse(fs.readFileSync(saved.sources[0].path,'utf8'))
  for(const [k,v] of Object.entries(saved.parameters))assert.equal(layout.models[k].variables.reduce((s,x)=>s+x.parameters,0),v)
})
test('different size units, Lab109 B and larger-storage counterexample',()=>{
  let r=representationSize();assert.deepEqual([r.position_ratio,r.scalar_ratio,r.byte_ratio],[64,48,12]);assert.equal(r.pixel_bytes,786432);assert.equal(r.latent_bytes,65536)
  r=representationSize({side:32,factor:4});assert.deepEqual([r.position_ratio,r.scalar_ratio,r.byte_ratio],[16,12,3])
  r=representationSize({factor:2,channels:16});assert.equal(r.position_ratio,4);assert.equal(r.byte_ratio,3/16)
  const f32=representationSize({pixelBytes:4});assert.equal(f32.byte_ratio,48)
})
test('collision risks match direct enumeration including degenerate class probabilities',()=>{
  for(const p of [0,.1,.5,.85,1])for(const y of [-1,-.3,0,.6,1]){
    const images=[[1,-1],[-1,1]],prob=[p,1-p],mse=(a,b)=>a.reduce((s,x,i)=>s+(x-b[i])**2,0)/2
    const direct=prob.reduce((s,w,i)=>s+w*mse(images[i],[y,-y]),0)
    const random=prob.reduce((s,w,i)=>s+w*prob.reduce((t,v,j)=>t+v*mse(images[i],images[j]),0),0)
    const r=collision({probability:p,prediction:y});close(r.deterministic_risk,direct);close(r.independent_correct_sampler_risk,random);close(r.deterministic_risk,r.minimum_risk+r.excess_risk)
  }
  assert.equal(collision().minimum_risk,1);assert.equal(collision().independent_correct_sampler_risk,2)
})
test('scale moments match exact discrete population and reversible given path',()=>{
  // U takes 0,2 equally: mean1,var1. Noise takes -1,1 independently: mean0,var1.
  for(const scale of [.25,1,4])for(const alphaBar of [.01,.64,.99]){
    const values=[0,2].flatMap(u=>[-1,1].map(e=>Math.sqrt(alphaBar)*scale*u+Math.sqrt(1-alphaBar)*e))
    const mean=values.reduce((a,b)=>a+b,0)/4,variance=values.reduce((a,b)=>a+(b-mean)**2,0)/4
    const r=latentScale({scale,alphaBar});close(r.noisy_mean,mean);close(r.signal_variance+r.noise_variance,variance);close(r.recovered_u,2)
    close(r.second_moment_SNR,2*r.variance_SNR)
  }
  close(latentScale({scale:2}).variance_SNR,4*latentScale().variance_SNR)
})
test('attention reproduces worked answer and all mask boundaries',()=>{
  const r=crossAttention();assert.deepEqual(r.weights,[[.5,.25,.25],[.25,.5,.25]]);assert.deepEqual(r.output,[[.25,.5],[0,.75]])
  const m=crossAttention({mask:'first-two'});close(m.output[0][0],2/3);close(m.output[1][1],2/3)
  for(const focus of [.25,1,4]){
    assert.deepEqual(crossAttention({mask:'first',focus}).output,[[1,0],[1,0]])
    const none=crossAttention({mask:'none',focus});assert.equal(none.valid,false);assert.equal(none.weights,null);assert.equal(none.output,null)
  }
})
test('paired K/V/mask permutation preserves outputs for every mask and focus',()=>{
  for(const focus of [.25,1,4])for(const mask of ['all','first-two','first']){
    const a=crossAttention({focus,mask}),b=crossAttention({focus,mask,permute:true})
    for(let i=0;i<2;i++){close(a.weights[i].reduce((s,x)=>s+x,0),1);for(let j=0;j<2;j++)close(a.output[i][j],b.output[i][j])}
    for(let i=0;i<3;i++)if(!b.readable[i])assert.equal(b.weights[0][i],0)
  }
})
test('CFG conventions have identical affine weights, including endpoints',()=>{
  for(const s of [0,1,2.5,4,5]){const r=guidanceMix(s);for(let j=0;j<2;j++)close(r.mixed[j],(1+r.scale_w)*r.conditional[j]-r.scale_w*r.unconditional[j]);assert.equal(r.quality,null)}
  assert.deepEqual(guidanceMix(0).mixed,guidanceMix().unconditional)
  for(let j=0;j<2;j++)close(guidanceMix(1).mixed[j],guidanceMix().conditional[j])
  close(guidanceMix(4).mixed[0],-1.6);close(guidanceMix(4).mixed[1],-1.9)
})
test('cost keeps per-image branch work separate from batch calls and final decoding',()=>{
  let r=cost({});assert.deepEqual([r.branch_sample_evaluations,r.batch_network_calls,r.per_image_decodes],[960,80,24]);assert.equal(r.per_rank_specified_state_bytes,7158380)
  r=cost({batch:10});assert.equal(r.batches,3);assert.equal(r.last_batch_images,4);assert.equal(r.batch_network_calls,60);assert.equal(r.branch_sample_evaluations,960)
  r=cost({guidance:1});assert.equal(r.branch_sample_evaluations,480);assert.equal(r.batch_network_calls,80)
  r=cost({route:'PIX'});assert.equal(r.per_image_decodes,0);assert.equal(r.first_stage_planned_updates,0);assert.equal(r.per_rank_frozen_first_bytes,0)
  for(const route of ['AE','KL','VQ']){r=cost({route});assert.equal(r.first_stage_parameters,saved.parameters[route]);assert.equal(r.first_stage_planned_updates,3000)}
})
test('all offered device/microbatch pairs preserve 24 or explicitly reject accumulation',()=>{
  for(const world of [1,2,4])for(const micro of [1,2,3,4,8]){
    const r=cost({world,micro});if(r.valid_accumulation){assert.equal(world*micro*r.accumulation,24);close(r.rank_sum_coefficient/world,1/24)}else{assert.equal(r.accumulation,null);assert.equal(r.rank_sum_coefficient,null)}
    assert.equal(r.per_rank_specified_state_bytes,7158380)
    for(const key of ['measured_wall_seconds','measured_peak_memory_bytes','measured_quality'])assert.equal(r[key],null)
  }
  assert.equal(cost({world:4,micro:8}).valid_accumulation,false)
})
test('invalid numeric values and unsupported choices do not silently coerce or clamp',()=>{
  for(const fn of [()=>representationSize({side:33,factor:8}),()=>representationSize({latentBytes:3}),()=>collision({probability:NaN}),()=>collision({prediction:2}),()=>latentScale({scale:0}),()=>latentScale({alphaBar:1}),()=>crossAttention({mask:'typo'}),()=>crossAttention({permute:'yes'}),()=>guidanceMix(-1),()=>cost({batch:0}),()=>cost({route:'unknown'}),()=>cost({world:2.5})])assert.throws(fn)
})
test('copy record preserves full-precision inputs, null measurements and source identities',()=>{
  const input={probability:.1,prediction:.333333333333},result=collision(input),r=JSON.parse(teachingRecord('collision',input,result,saved.sources))
  assert.deepEqual(r.input,input);assert.deepEqual(r.result,result);assert.deepEqual(r.sources,saved.sources);assert.equal(r.kind,'deterministic_teaching_calculation')
  assert.equal(JSON.parse(teachingRecord('cost',{},cost({}),saved.sources)).result.measured_quality,null)
})
