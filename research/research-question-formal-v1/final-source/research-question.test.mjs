import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import crypto from 'node:crypto'
import {researchExample,asNumber} from '../docs/.vitepress/theme/utils/research-question.mjs'
const examples=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/research-question-examples.json'))
const oracle=JSON.parse(fs.readFileSync('research/research-question-ui-oracles-v1/oracles.json'))
test('research widget uses unchanged authored input and Python oracle sources',()=>{
  assert.deepEqual(examples.input,JSON.parse(fs.readFileSync('labs/115-research-question/author-cases-v1.json')))
  for(const s of oracle.sources){const b=fs.readFileSync(s.path);assert.equal(b.length,s.bytes);assert.equal(crypto.createHash('sha256').update(b).digest('hex'),s.sha256)}
})
for(const row of oracle.cases)test('research state '+row.state+' matches Python exact counts and both averages',()=>{
  const r=researchExample(examples.input,{q6:row.state})
  assert.deepEqual(r.conditions,row.summary.conditions)
  for(const key of ['question_weighted_difference','equal_parent_difference','difference_bounds'])assert.deepEqual(r[key],row.summary[key])
  assert.deepEqual(r.rows.map(x=>x.difference),row.summary.paired_differences)
  assert.deepEqual(Object.fromEntries(r.parents.map(x=>[x.id,x.difference])),row.summary.parent_differences)
})
test('parent weighting changes each question weight while preserving all outcomes',()=>{
  const a=researchExample(examples.input),b=researchExample(examples.input,{weighting:'parent'})
  assert.equal(a.difference,'3/8');assert.equal(b.difference,'1/3');assert.deepEqual(a.rows.map(r=>[r.A,r.B]),b.rows.map(r=>[r.A,r.B]))
  assert.deepEqual(b.rows.map(r=>r.weight),['1/6','1/6','1/6','1/6','1/12','1/12','1/12','1/12'])
  assert.deepEqual(b.parents.map(p=>p.total_weight),['1/3','1/3','1/3']);assert.equal(b.rows[2].contribution,'-1/6')
})
test('the unresolved material-weighted bound contains each possible completed outcome',()=>{
  const unknown=researchExample(examples.input,{weighting:'parent',q6:'not_run'})
  assert.equal(unknown.difference,null);assert.deepEqual(unknown.bounds,['1/3','5/12'])
  assert.equal(researchExample(examples.input,{weighting:'parent',q6:'failure'}).difference,unknown.bounds[0])
  assert.equal(researchExample(examples.input,{weighting:'parent',q6:'success'}).difference,unknown.bounds[1])
})
test('one instance cannot mutate the shared author input',()=>{
  const before=JSON.stringify(examples.input);const r=researchExample(examples.input,{q6:'success'});r.rows[0].A.success=false
  assert.equal(JSON.stringify(examples.input),before);assert.equal(researchExample(examples.input).conditions.A.success,3)
})
test('unsupported selections fail rather than silently choosing another research question',()=>{
  assert.throws(()=>researchExample(examples.input,{weighting:'best'}),/invalid_weighting/)
  assert.throws(()=>researchExample(examples.input,{q6:'unknown'}),/invalid_q6_state/)
  assert.throws(()=>asNumber('1/0'),/zero_denominator/)
})
