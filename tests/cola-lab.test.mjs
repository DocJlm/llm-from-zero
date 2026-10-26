import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { latentProbability, blockLedger, eventLabel, number } from '../docs/.vitepress/theme/utils/cola-lab.mjs'
const oracles=JSON.parse(fs.readFileSync('research/cola-formal-v1/scalar-oracles.json','utf8'))
const value=x=>{const a=x.split('/').map(Number);return a.length===2?a[0]/a[1]:a[0]}
const close=(a,b)=>assert.ok(Math.abs(a-b)<=1e-10*Math.max(1,Math.abs(b)),`${a} != ${b}`)
test('48 finite mixtures agree with independent Python exact-fraction references',()=>{
 for(const row of oracles.probabilities){const x=latentProbability(...row.input,row.exact),y=row.result
  close(x.marginal,value(y.marginal_A));close(x.logProbability,y.log_probability);close(x.elbo,y.elbo);close(x.gap,y.posterior_kl)
  for(let i=0;i<2;i++){close(x.posterior[i],value(y.posterior_A[i]));close(x.weights[i],value(y.importance_weights[i]))}
  close(x.logProbability-x.elbo,x.gap);if(row.exact)close(x.gap,0)
 }
})
test('constant decoder separates actual event probability from bad-q estimate',()=>{
 const x=latentProbability(.99,1,1,.01);assert.equal(x.marginal,1);close(x.truePerplexity,1);close(x.elboPerplexity,90.307223630534)
 const y=latentProbability(.99,1,1,.01,true);close(y.elboPerplexity,1);close(y.gap,0)
})
test('all twelve representative block ledgers match Python events and tokens',()=>{
 for(const row of oracles.flows){const x=blockLedger(row.input);const {width,...body}=x;assert.equal(width,row.input.block*row.input.patch);assert.deepEqual(body,row.result)}
})
test('budget and EOS closed forms hold across 1248 aligned UI combinations',()=>{
 let cases=0
 for(const block of [2,4,8])for(const patch of [1,2])for(let prefix=0;prefix<=16;prefix++)for(const budget of [0,1,5,12])for(const eos of [-1,0,1,4]){
  if(prefix%patch)continue;cases++
  const x=blockLedger({block,patch,prefix,budget,eos,steps:3}),n=eos<0?budget:Math.min(budget,eos+1),width=block*patch
  const blocks=n?Math.ceil((prefix%width+n)/width):0
  assert.equal(x.returned.length,n);assert.equal(x.blocks.length,blocks);assert.equal(x.counts.denoise,blocks*6)
  assert.equal(x.counts.commit,blocks);assert.equal(x.counts.decode,blocks)
  assert.equal(x.events.length,Object.values(x.counts).reduce((a,b)=>a+b,0));if(n&&eos<budget&&eos>=0)assert.equal(x.returned.at(-1),'EOS')
 }
 assert.equal(cases,1248)
})
test('invalid parameters cannot leak a stale plan and labels are bounded',()=>{
 for(const input of [{prefix:3,patch:2},{budget:-1},{steps:0},{prefix:NaN},{eos:1.5},{block:0}])assert.throws(()=>blockLedger(input),RangeError)
 for(const args of [[0,.5,.5,.5],[.5,0,.5,.5],[.5,.5,1.01,.5],[.5,.5,.5,NaN]])assert.throws(()=>latentProbability(...args),RangeError)
 assert.match(eventLabel(null),/尚未推进/);assert.match(eventLabel({kind:'encode',tokens:3}),/3个/)
 assert.equal(number(10),'10');assert.equal(number(0),'0')
})
