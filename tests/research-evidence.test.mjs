import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import crypto from 'node:crypto'
import {rateEvidence,formulaEvidence} from '../docs/.vitepress/theme/utils/research-evidence.mjs'
const examples=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/research-evidence-examples.json'))
const oracle=JSON.parse(fs.readFileSync('research/research-evidence-ui-oracles-v1/oracles.json'))
const report=JSON.parse(fs.readFileSync('labs/116-evidence-reading/results/reference-v1/arithmetic/report.json'))
test('evidence widget preserves transcribed input and actual Python source identities',()=>{
  assert.deepEqual(examples.input,JSON.parse(fs.readFileSync('labs/116-evidence-reading/numeric-inputs-v1.json')))
  for(const s of oracle.sources){const b=fs.readFileSync(s.path);assert.equal(b.length,s.bytes);assert.equal(crypto.createHash('sha256').update(b).digest('hex'),s.sha256)}
})
for(const [basis,key] of [['throughput','throughput_relative_increase'],['time','fixed_work_time_relative_reduction']])test('evidence rate denominator '+basis+' agrees with retained exact arithmetic',()=>{
  const r=rateEvidence(examples.input,basis)
  for(const name of Object.keys(r.rates))assert.equal(r.rates[name],report.rates[name])
  assert.equal(r.selected_fraction,report.rates[key]);assert.equal(r.model_execution,false)
})
for(const row of oracle.cases)test(`evidence bases p=${row.p} ${row.relation} match Python definition and printed expression`,()=>{
  const r=formulaEvidence(row.p,row.relation)
  for(const [key,value] of Object.entries(row.result))assert.deepEqual(r[key],value)
  const dot=(a,b)=>a.reduce((sum,x,i)=>sum+x*b[i],0)
  for(const basis of [r.bases.U,r.bases.V])for(let i=0;i<row.p;i++)for(let j=0;j<row.p;j++)assert.equal(dot(basis[i],basis[j]),Number(i===j))
  const crossSquared=r.bases.U.reduce((sum,u)=>sum+r.bases.V.reduce((vsum,v)=>vsum+dot(u,v)**2,0),0)
  assert.equal(String(crossSquared),r.sum_sigma_squared);assert.equal(r.model_execution,false)
})
test('unit, tilted and perpendicular directions agree with independent rational arithmetic',()=>{
  const audit=JSON.parse(fs.readFileSync('research/first-edition-review/part17-lab116-audit.json'))
  assert.equal(audit.orthonormal_cases.length,6)
  for(const {p,relation,result} of audit.orthonormal_cases){
    const r=formulaEvidence(p,relation)
    for(const [key,expected] of Object.entries(result))assert.deepEqual(r[key],expected)
    const dot=(x,y)=>x.reduce((s,v,i)=>s+v*y[i],0)
    for(let i=0;i<p;i++)for(let j=0;j<p;j++){
      for(const m of [r.bases.U,r.bases.V])assert.equal(dot(m[i],m[j]),Number(i===j))
      assert.equal(dot(r.bases.U[i],r.bases.V[j]),i===j?r.singular_values[i]:0)
    }
    assert.equal(r.difference,p===1?'0':'1/2')
  }
})
test('evidence calculations do not change the shared source or other instances',()=>{
  const before=JSON.stringify(examples);rateEvidence(examples.input,'time');const r=formulaEvidence(2,'same');r.bases.U[0][0]=99
  assert.equal(JSON.stringify(examples),before);assert.equal(formulaEvidence(2,'same').bases.U[0][0],1)
})
test('unsupported formula states and zero rates fail rather than yielding a result',()=>{
  assert.throws(()=>formulaEvidence(0,'same'),/unsupported_dimension/);assert.throws(()=>formulaEvidence(2,'similar'),/unsupported_relation/)
  assert.throws(()=>rateEvidence(examples.input,'faster'),/invalid_basis/)
  const bad=structuredClone(examples.input);bad.throughput.baseline='0';assert.throws(()=>rateEvidence(bad),/nonpositive_rate/)
})
