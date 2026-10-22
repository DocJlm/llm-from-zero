import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';import {cispoWeights,responseWeights} from '../docs/.vitepress/theme/utils/cispo.mjs';
const reference=JSON.parse(fs.readFileSync(new URL('./fixtures/minimax-m1-ui.json',import.meta.url),'utf8'));
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-12,`${a} != ${b}`);
test('CISPO interface agrees with90 independent scalar and finite-difference references',()=>{
 for(const r of reference.scalar){const actual=cispoWeights(...r.input);for(const [key,value] of Object.entries(r.expected))near(actual[key],value)}
});
test('integer probability boundaries preserve strict masks and do not invent a kink derivative',()=>{
 for(const r of reference.boundary){const a=cispoWeights(...r.input);near(a.ppo,r.ppo);near(a.cispo,r.cispo);assert.equal(a.noDetach===null,r.wrong_upper_kink);if(r.advantage_zero)assert.equal(a.noDetach,0)}
});
test('per-question length weights agree with128 exact Fraction references',()=>{
 for(const r of reference.length){const a=responseWeights(r.input);for(const k of ['tokenMass','sampleMass','pooledMass','total'])near(a[k],r[k]);a.groups.forEach((g,i)=>near(g.tokenMass,r.groupMasses[i]))}
});
test('CISPO workbenches reject missing, nonfinite and out-of-contract input',()=>{
 for(const p of [0,100,NaN,Infinity,'2',null,true,2.5])assert.throws(()=>cispoWeights(p,5),RangeError);
 for(const a of [2,null,true])assert.throws(()=>cispoWeights(2,5,a),RangeError);
 for(const a of [2,null,true])assert.throws(()=>cispoWeights(2,5,1,a),RangeError);
 for(const g of [[],[{},{}],null,[{positive:0,negative:8}],[{positive:2,negative:33}],[{positive:2,negative:NaN}],Array(3).fill({positive:2,negative:8})])assert.throws(()=>responseWeights(g),RangeError);
});
