import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {gradients,updateComparison,clipPair,zeroGradientDecay,formatScalar} from '../docs/.vitepress/theme/utils/gradient-shrink.mjs'
const read=p=>JSON.parse(fs.readFileSync(new URL(p,import.meta.url),'utf8'))
const reference=read('../research/glm130b-formal-v1/ui-cpu-reference-v1.json'),c=reference.case
const original=read('../labs/127-glm130b-gradient-shrink/results/cpu-v2/report.json')
function close(actual,expected,label){
  if(expected===null)return assert.equal(actual,null,label)
  assert.ok(Math.abs(actual-expected)<=2e-12*Math.max(1,Math.abs(expected)),`${label}: ${actual} vs ${expected}`)
}
test('24 scalar path/forward UI rows agree with independent CPU autograd',()=>{
  for(const row of reference.gradients){const actual=gradients(c,row.alpha,row.mode,row.shared);for(const key of ['output','loss','embedding','projection'])close(actual[key],row[key],`${JSON.stringify(row)} ${key}`)}
})
test('72 updates across optimizers, histories, clipping and alpha agree with CPU',()=>{
  for(const row of reference.updates){const actual=updateComparison(c,row);actual.before.forEach((n,i)=>close(n,row.before[i],'start'))
    actual.rows.forEach((r,i)=>{const expected=row.rows[i];assert.equal(r.mode,expected.mode);for(const key of ['output','loss','coefficient'])close(r[key],expected[key],key)
      for(const key of ['raw','used','rates','after','delta'])r[key].forEach((n,j)=>close(n,expected[key][j],`${key} ${i}/${j}`))})}
})
test('original Lab127 saved clip and zero-gradient decay cases retain their meanings',()=>{
  for(const row of original.global_clipping){const actual=clipPair(row.before,c.clip_norm);close(actual.norm,row.norm_before,'norm');actual.after.forEach((n,i)=>close(n,row.after[i],'clipped'))}
  zeroGradientDecay(c).forEach((n,i)=>close(n,original.first_steps.at(-1).delta[i],'decay'))
})
test('zero alpha blocks just one path; historical Adam can still move while lr zero does not',()=>{
  assert.equal(gradients(c,0,'egs').embedding,0);assert.equal(gradients(c,0,'egs',true).embedding,6)
  const rows=updateComparison(c,{alpha:0,history:true}).rows;assert.ok(rows[1].delta[0]>0);assert.equal(rows[2].delta[0],0)
  assert.equal(gradients(c,.1,'forward_scale').output,.6000000000000001)
})
test('alpha one collapses three choices; global clipping affects the other parameter under SGD',()=>{
  for(const optimizer of ['SGD','AdamW']){const rows=updateComparison(c,{alpha:1,optimizer}).rows;assert.deepEqual(rows[0].delta,rows[1].delta);assert.deepEqual(rows[0].delta,rows[2].delta)}
  const rows=updateComparison(c,{alpha:.1,optimizer:'SGD',clip:true}).rows;assert.equal(rows[0].raw[1],rows[1].raw[1]);assert.ok(rows[1].delta[1]>rows[0].delta[1])
})
test('invalid UI conditions fail explicitly and displayed zeros stay legible',()=>{
  for(const alpha of [-1,2,NaN,Infinity])assert.throws(()=>gradients(c,alpha),RangeError)
  assert.throws(()=>updateComparison(c,{optimizer:'unknown'}),RangeError);assert.throws(()=>updateComparison(c,{optimizer:'SGD',history:true}),RangeError)
  assert.equal(formatScalar(-0),'0');assert.equal(formatScalar(null),'—');assert.equal(formatScalar(.0074922221408),'0.007492222')
})
