import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { skippedInputs, readInput } from './support/sparse-inputs.mjs'
import crypto from 'node:crypto'
import {forwardChain,twoPointPosterior,pixelProbability,samplingStep,moments,compareDistributions,resourcePlan,gradientCounterexample,teachingRecord} from '../docs/.vitepress/theme/utils/image-diffusion.mjs'
const data=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/image-diffusion-examples.json','utf8'))
const close=(a,b,e=1e-11)=>assert.ok(Math.abs(a-b)<=e,`${a} != ${b}`)
test('saved browser export binds eleven unchanged source files',()=>{
 assert.equal(data.sources.length,11)
 const skipped=skippedInputs(data.sources.map(r=>r.path),name=>data.sources.some(r=>r.path===name))
 for(const s of data.sources){const b=readInput(s.path,skipped);assert.equal(b.length,s.bytes);assert.equal(crypto.createHash('sha256').update(b).digest('hex'),s.sha256)}
 assert.equal(data.unet.parameters,35746307);assert.equal(data.unet.parameter_tensors,328)
 assert.equal(data.unet.skips.length,12);assert.equal(data.unet.trace.length,9)
 assert.equal(data.unet.skips.reduce((s,r)=>s+r.elements_per_sample,0),618496)
})
test('two-step UI uses saved chain and joint covariance observations',()=>{
 const r=forwardChain();close(r.x1,.2);close(r.x2,.46)
 for(const [key,old] of [['alpha_bar','alpha_bar'],['variance2','conditional_variance'],['standardized_noise','standard_noise']])close(r[key],data.forward_reference[old])
 close(r.covariance.markov,data.covariance_reference.markov_covariance)
 close(r.covariance.shared,data.covariance_reference.shared_noise_covariance)
 assert.equal(r.covariance.independent,0)
 assert.deepEqual(forwardChain({z1:2,z2:-2}).covariance,r.covariance)
})
test('posterior and minimum risk match saved direct-likelihood answers',()=>{
 for(const old of data.posterior_reference){const r=twoPointPosterior(old.observation);close(r.p_plus,old.p_plus_one);close(r.mean_x,old.x_conditional_mean);close(r.mean_noise,old.noise_conditional_mean);close(r.minimum_MSE,old.minimum_noise_MSE)}
 for(const x of [-1.5,0,.45,1.5]){const r=twoPointPosterior(x,.37);close(r.MSE,r.minimum_MSE+r.excess_MSE);const best=twoPointPosterior(x,r.mean_noise);close(best.MSE,best.minimum_MSE)}
})
test('all 256 numerical bins match saved erf probabilities, with complete mass',()=>{
 let sum=0
 for(const old of data.decoder_reference){const r=pixelProbability(old.pixel);close(r.probability,old.probability,2e-10);sum+=r.probability}
 close(sum,1,2e-9)
 assert.equal(pixelProbability(0).lower,'-inf');assert.equal(pixelProbability(255).upper,'+inf')
})
test('narrow and displaced decoder mass, symmetry and density/probability separation',()=>{
 for(const [mu,sigma] of [[0,.05],[1.7,.1],[-1.7,.1],[.35,1.5]]){
  let sum=0
  for(let k=0;k<256;k++){const r=pixelProbability(k,mu,sigma);assert.ok(r.probability>=0&&r.probability<=1+1e-10);sum+=r.probability}
  close(sum,1,2e-9)
 }
 close(pixelProbability(0,.3,.6).probability,pixelProbability(255,-.3,.6).probability)
 assert.ok(pixelProbability(128,1/255,.05).density_at_center>1)
})
for(const old of data.sampler_reference.filter(r=>r.id!=='larger_DDPM_variance'))test('sampler matches saved '+old.id,()=>{
 const isClip=old.id.startsWith('clipped'), r=samplingStep({xt:isClip?1:.5,epsilon:isClip?-1:.25,
 eta:old.id==='posterior_noise'?1:0,as:old.id==='clean_endpoint'?1:.64,
 clip:old.id==='clipped_original_epsilon'?'keep':old.id==='clipped_rederived_epsilon'?'recompute':'none'})
 for(const key of ['x0_prediction','x0_used','epsilon_used','sigma_squared','direction','mean','result'])close(r[key],old[key])
})
test('eta0 ignores given extra noise, clipping cannot silently replace the noisy state',()=>{
 close(samplingStep({z:2}).result,samplingStep({z:-2}).result)
 close(samplingStep({xt:1,epsilon:-1,clip:'recompute'}).result,1.1)
})
test('saved list mismatch evidence remains separate from scalar updates',()=>{
 assert.equal(data.schedules['ddim50-trailing'].mismatches.length,0)
 assert.equal(data.schedules['ddim50-linspace'].mismatches.length,19)
 assert.equal(data.schedules['ddim333-trailing'].mismatches.length,1)
 assert.deepEqual(data.schedules['ddim50-linspace'].mismatches[0],{index:1,current:979,listed_next:958,step_target:959})
})
test('moment-matched counterexample agrees with saved distribution calculation',()=>{
 const r=compareDistributions();close(r.reference_stats.variance,8/7);close(r.generated_stats.variance,8/7)
 close(r.gaussian_distance,data.evaluation_reference.moment_gaussian_distance)
 close(r.empirical_W2_squared,data.evaluation_reference.empirical_w2_squared)
 close(compareDistributions('same').empirical_W2_squared,0)
 close(compareDistributions('same',2).gaussian_distance,4)
 close(compareDistributions('same',2).empirical_W2_squared,4)
 close(compareDistributions('collapse').empirical_W2_squared,2)
})
test('resource slots independently cover exact global positions for valid choices',()=>{
 for(const [name,m] of Object.entries(data.models))for(const world of [1,2,4])for(const microbatch of [1,2,4,8,16,32,64]){
  const r=resourcePlan({parameters:m.parameters,globalBatch:m.global_batch,world,microbatch})
  if(!r.valid){assert.equal(r.accumulation,null);assert.deepEqual(r.ranks,[]);continue}
  const slots=[]
  r.ranks.forEach((windows,rank)=>windows.forEach((window,a)=>{
   for(let i=window.start;i<window.end;i++){assert.equal(Math.floor(i/microbatch)%world,rank);assert.equal(Math.floor(i/(microbatch*world)),a);slots.push(i)}
  }))
  assert.equal(new Set(slots).size,m.global_batch);assert.deepEqual(slots.sort((a,b)=>a-b),Array.from({length:m.global_batch},(_,i)=>i))
  assert.equal(r.states_per_rank_bytes,data.resource_reference[name].five_dense_states_bytes)
 }
})
test('more DDP cards and low precision do not divide fixed FP32 state memory',()=>{
 const base=resourcePlan()
 for(const world of [1,2,4])for(const precision of ['fp32','bf16','fp16']){
  const r=resourcePlan({world,precision});assert.equal(r.states_per_rank_bytes,base.states_per_rank_bytes);assert.equal(r.actual_peak_bytes,null)
 }
 assert.equal(resourcePlan({world:4,microbatch:64}).valid,false)
 assert.equal(resourcePlan({world:2}).ideal_ring_send_bytes,142985228)
 assert.equal(resourcePlan({world:4}).ideal_ring_send_bytes,214477842)
})
test('clipping masks all three distinct given gradients',()=>{
 assert.deepEqual(gradientCounterexample().displayed,[4.2,4.75,5.125])
 assert.deepEqual(gradientCounterexample(true).displayed,[1,1,1])
})
test('invalid schemas are rejected rather than silently coerced or clamped',()=>{
 for(const beta of [0,1,NaN,true,'0.36'])assert.throws(()=>forwardChain({beta}))
 for(const x of [NaN,Infinity,'0'])assert.throws(()=>twoPointPosterior(x))
 assert.throws(()=>pixelProbability(256));assert.throws(()=>pixelProbability(1,0,0))
 assert.throws(()=>samplingStep({eta:2}));assert.throws(()=>samplingStep({at:.8,as:.6}));assert.throws(()=>samplingStep({clip:'unknown'}))
 assert.throws(()=>moments([1]));assert.throws(()=>compareDistributions('unknown'))
 assert.throws(()=>resourcePlan({world:3}));assert.throws(()=>resourcePlan({microbatch:1.5}))
})
test('export preserves conditions and no measured result can be inferred from null',()=>{
 const r=JSON.parse(teachingRecord('resources',{world:4},resourcePlan({world:4}),data.sources))
 assert.equal(r.input.world,4);assert.equal(r.result.actual_peak_bytes,null);assert.equal(r.result.actual_seconds,null)
 assert.match(r.scope,/not model training/);assert.equal(r.sources.length,11)
})
