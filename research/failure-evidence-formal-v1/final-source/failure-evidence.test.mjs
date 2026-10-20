import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import crypto from 'node:crypto'
import {archivedRecord,intervalRecord,intervalPosition,decisionText} from '../docs/.vitepress/theme/utils/failure-evidence.mjs'
const data=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/failure-evidence-examples.json'))
test('failure evidence UI retains exact source bytes and distinguishes authored scenarios',()=>{
  for(const source of data.sources){
    const b=fs.readFileSync(source.path)
    assert.equal(b.length,source.bytes)
    assert.equal(crypto.createHash('sha256').update(b).digest('hex'),source.sha256)
  }
  assert.deepEqual(data.archive,JSON.parse(fs.readFileSync(data.sources[0].path)))
  assert.deepEqual(data.report,JSON.parse(fs.readFileSync(data.sources[3].path)))
  assert.equal(data.report.input_provenance,'author_assumptions_not_observed_model_data')
  assert.equal(data.report.model_executed,false)
})
test('archive selection preserves observations, interpretations and six evidence identities',()=>{
  assert.equal(data.archive.cases.reduce((n,c)=>n+c.evidence.length,0),6)
  for(const c of data.archive.cases)assert.deepEqual(archivedRecord(data,c.id),c)
  const c=archivedRecord(data,'zero_increment_control')
  assert.deepEqual(c.observed.map(r=>r.passed),[false,false,true,true])
  c.evidence[0].sha256='changed'
  assert.notEqual(archivedRecord(data,c.id).evidence[0].sha256,'changed')
  assert.throws(()=>archivedRecord(data,'missing'))
})
test('five scenarios retain distinct two-test combinations and sign',()=>{
  const cases=data.report.cases.map(c=>intervalRecord(data,c.id))
  assert.deepEqual(cases.map(c=>[c.zero_test.reject,c.equivalence_test.reject_union_null]),[
    [false,false],[false,true],[true,true],[true,false],[true,false]])
  assert.ok(cases[3].zero_test.interval[0]>0)
  assert.ok(cases[4].zero_test.interval[1]<0)
  cases[0].zero_test.interval[0]=123
  assert.notEqual(intervalRecord(data).zero_test.interval[0],123)
  assert.throws(()=>intervalRecord(data,'unknown'))
})
test('fixed chart keeps all endpoints, zero and margins in a common scale without clipping',()=>{
  assert.equal(intervalPosition(-.6),70);assert.equal(intervalPosition(0),310);assert.equal(intervalPosition(.6),550)
  assert.ok(Math.abs(intervalPosition(-.2)+intervalPosition(.2)-620)<1e-10)
  for(const c of data.report.cases){
    for(const t of [c.zero_test,c.equivalence_test]){
      const [a,b]=t.interval.map(intervalPosition)
      assert.ok(a<=intervalPosition(c.estimate)&&intervalPosition(c.estimate)<=b)
    }
  }
  for(const v of [NaN,Infinity,-.61,.61,'0'])assert.throws(()=>intervalPosition(v))
  const changed=structuredClone(data);changed.report.cases[0].zero_test.interval[0]=-1
  assert.throws(()=>intervalRecord(changed))
})
test('decision labels preserve uncertainty and reject truthy substitutes',()=>{
  assert.equal(decisionText(false,'zero'),'未拒绝零差异')
  assert.equal(decisionText(false,'equivalence'),'尚不支持等效')
  assert.equal(decisionText(null,'zero'),'临界位置，需精度复核')
  assert.equal(decisionText(null,'equivalence'),'临界位置，需精度复核')
  assert.throws(()=>decisionText('false','zero'))
  assert.throws(()=>decisionText(true,'unknown'))
})
