import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs'
import {maskCase,cacheCase,fractionValue} from '../docs/.vitepress/theme/utils/stable-block-lab.mjs'
const source=JSON.parse(fs.readFileSync('labs/52-diffusion-language/stable-block-companion-v1/results/reference-v1/mask-cases.json','utf8'))
test('all 45 UI distributions preserve independently verified exact source values',()=>{
 for(const x of source){const y=maskCase(x.block,x.probability,x.policy);assert.equal(y.empty,x.empty);assert.equal(y.expected,x.expected);assert.deepEqual(y.histogram.map(r=>r.exact),x.histogram);assert.ok(Math.abs(y.histogram.reduce((s,r)=>s+r.value,0)-1)<1e-12);assert.ok(Math.abs(y.histogram.reduce((s,r)=>s+r.count*r.value,0)-y.expectedValue)<1e-12)}
})
test('all 27 cache examples obey full call count and prefix preservation',()=>{
 for(let p=0;p<=8;p++)for(const steps of [4,8,16]){const x=cacheCase(p,steps);const blocks=Math.ceil((p+8)/4)-Math.floor(p/4);assert.equal(x.commit_calls,blocks);assert.equal(x.total_calls,x.nfe_style_count+Number(p>=4));assert.equal(x.events.length,x.total_calls);for(const e of x.events)assert.deepEqual(e.tokens.slice(0,p),Array.from({length:p},(_,i)=>'p'+i))}
})
test('fixed probability and uniform schedule are different questions',()=>{
 assert.equal(maskCase(4,'1/4','raw').empty,'81/256');assert.equal(maskCase(4,'uniform','raw').empty,'1/5');assert.equal(maskCase(4,'uniform','clipped').empty,'81/640');assert.equal(maskCase(4,'uniform','nonempty').expected,'1441/640');assert.equal(cacheCase(5,8).total_calls,12)
})
test('unsupported selectors and malformed fractions fail explicitly',()=>{
 for(const args of [[4,'0','raw'],[3,'1/4','raw'],[4,'1/4','other']])assert.throws(()=>maskCase(...args),RangeError)
 for(const args of [[-1,8],[1,7],[1.5,8]])assert.throws(()=>cacheCase(...args),RangeError)
 for(const x of ['NaN','1/0','-1','1/2/3',null])assert.throws(()=>fractionValue(x),TypeError)
})
