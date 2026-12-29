import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { prefixGradient, describeStep } from '../docs/.vitepress/theme/utils/prefix-gradient.mjs'
const read = p => JSON.parse(readFileSync(p,'utf8'))
const lab = read('research/first-edition-review/part10d-goals-20261229-labs.json')
const data = read('docs/.vitepress/theme/data/prefix-gradient.json')

test('The root gradient includes a separate state-visitation term',()=>{
  assert.deepEqual(data,lab.cases)
  assert.equal(lab.points,198)
  assert.ok(lab.maxError<5e-10)
  assert.equal(data.rows.length,14)
  for (const row of data.rows) {
    const estimate=prefixGradient(row.percent,row.kind)
    for(const [key,v] of Object.entries(estimate))assert.ok(Math.abs(row[key]-v)<1e-13)
  }
})
test('The two updates disagree at 58 percent and only one stops at 60',()=>{
  const result=prefixGradient(58,'KL')
  assert.equal(describeStep(result.fixed),'调高')
  assert.equal(describeStep(result.full),'调低')
  assert.equal(describeStep(prefixGradient(60,'KL').fixed),'不变')
  assert.equal(describeStep(prefixGradient(60,'KL').full),'调低')
})
test('Only the extra gradient changes when the two successor entropies differ',()=>{
  for(let i=1;i<100;i++){
    const p=i/100, h=x=>-x*Math.log(x)-(1-x)*Math.log(1-x)
    const ce=prefixGradient(i,'CE'), kl=prefixGradient(i,'KL')
    assert.equal(ce.fixed,kl.fixed)
    assert.ok(Math.abs(ce.full-kl.full-(h(.55)-h(.05))*p*(1-p)/2)<1e-13)
    assert.ok(Math.abs(ce.loss-kl.loss-(h(.6)+p*h(.55)+(1-p)*h(.05))/2)<1e-13)
  }
})
test('The two-step toy calculation does not silently accept infinite logits',()=>{
  for (const n of [0,100,1.5,Infinity,NaN])assert.throws(()=>prefixGradient(n,'CE'))
  assert.throws(()=>prefixGradient(58,'reverse'))
})
