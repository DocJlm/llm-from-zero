import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {pool,curriculum,tail,decimal,percent} from '../docs/.vitepress/theme/utils/glmv-curriculum.mjs'
const reference=JSON.parse(fs.readFileSync(new URL('../research/glmv-formal-v1/ui-reference-v1.json',import.meta.url)))
const near=(a,b)=>b===null?assert.equal(a,null):assert.ok(Math.abs(a-b)<1e-12,`${a} != ${b}`)
test('GLMV pool and full histogram match independent exact Fraction values in80 states',()=>{
 assert.equal(reference.pool.length,80)
 for(const r of reference.pool){const a=pool(r.p,r.k,String(r.m));assert.equal(a.valid,true)
  for(const key of ['q','expected','probability','min95','expectationBudget','answersPerRetained'])near(a[key],r[key])
  for(let i=0;i<r.histogram.length;i++){near(a.histogram[i].probability,r.histogram[i].probability);assert.equal(a.histogram[i].retained,r.histogram[i].retained)}
 }
})
test('GLMV domain distribution and EMA ordering match24 exact CPU states including zero denominator',()=>{
 assert.equal(reference.curriculum.length,24)
 for(const r of reference.curriculum){const a=curriculum(r.k,r.step);assert.equal(a.defined,r.defined)
  for(let i=0;i<4;i++){near(a.domains[i].q,r.q[i]);near(a.domains[i].share,r.shares[i])}
  near(a.selected.ratio,r.ratio);near(a.selected.inverse,r.inverse);assert.equal(a.selected.attempts,r.attempts);assert.equal(a.selected.capped,r.capped)
 }
})
test('GLMV expectation is not a budget guarantee and95 percent budget is minimal',()=>{
 const a=pool(.5,4,'10'),b=pool(.5,4,'11');assert.equal(a.expected,8.75);assert.ok(a.probability<.9);assert.ok(b.probability>.95)
 assert.equal(a.min95,11);assert.equal(a.expectationBudget,10)
 for(const r of reference.pool)if(r.min95!==null){assert.ok(tail(r.min95,8,r.q)>=.95);assert.ok(tail(r.min95-1,8,r.q)<.95)}
})
test('GLMV endpoints distinguish impossibility from undefined retained share',()=>{
 for(const [p,k] of [[0,4],[1,8],[.5,1]]){const a=pool(p,k);assert.equal(a.q,0);assert.equal(a.probability,0);assert.equal(a.min95,null);assert.equal(a.answersPerRetained,null)}
 assert.equal(curriculum(1).defined,false);assert.equal(curriculum(1).domains[0].share,null)
 assert.equal(curriculum(4).domains[0].share,0)
})
test('GLMV budget input rejects blank, noninteger, nonfinite and excessive work',()=>{
 for(const m of ['', ' ', '0', '-1', '1.5', '1e2', '129', 'Infinity',false,null])assert.equal(pool(.5,4,m).valid,false)
 for(const m of ['1','128',' 11 '])assert.equal(pool(.5,4,m).valid,true)
 assert.throws(()=>pool(.2,4),RangeError);assert.throws(()=>curriculum(4,0),RangeError)
})
test('GLMV format preserves undefined and explicit EMA cap branch',()=>{
 assert.equal(decimal(null),'无定义');assert.equal(percent(null),'无定义');assert.equal(percent(.875),'87.5%')
 assert.equal(curriculum(4,5).selected.raw,null);assert.equal(curriculum(4,5).selected.ratio,5)
 assert.equal(curriculum(4,2).selected.ratio,3);near(curriculum(4,2).selected.inverse,8/3)
})
