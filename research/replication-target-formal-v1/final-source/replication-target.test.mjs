import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import crypto from 'node:crypto'
import {sensitivityRecord,traceRecord,displayValue} from '../docs/.vitepress/theme/utils/replication-target.mjs'
const data=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/replication-target-examples.json'))
const report=JSON.parse(fs.readFileSync('labs/117-replication-target/results/reference-v1/execution/report.json'))
test('replication viewer preserves all nine real recorded cases and source identities',()=>{
  assert.deepEqual(data.cases,report.cases);assert.equal(data.cases.length,9)
  for(const s of data.sources){const bytes=fs.readFileSync(s.path);assert.equal(bytes.length,s.bytes);assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),s.sha256)}
})
for(const reference of ['declared','missing','double'])test('replication sensitivity '+reference+' keeps genuine zero/nonzero outcomes',()=>{
  for(const zero of [false,true]){
    const result=sensitivityRecord(data,{zero,reference})
    const run=report.cases.find(c=>c.dtype==='float64'&&!c.fan_in_fan_out&&c.merge_weights&&c.zero_b_control===zero)
    const comparison=reference==='declared'?run.states[0].output_comparison:run.sensitivity_controls.find(c=>c.reference_variant===reference).comparison
    assert.deepEqual(result.comparison,comparison);assert.deepEqual(result.actual,run.states[0].output)
    assert.equal(result.comparison.passed,zero||reference==='declared')
    assert.equal(result.passed_coordinates,result.rows.filter(r=>r.error<=r.allowed).length)
  }
})
for(const dtype of ['float64','float32'])test('replication '+dtype+' traces retain each stored orientation, merge flag and transition',()=>{
  for(const fan of [false,true])for(const merge of [false,true]){
    const run=report.cases.find(c=>c.dtype===dtype&&c.fan_in_fan_out===fan&&c.merge_weights===merge&&!c.zero_b_control)
    for(const state of run.states){
      const selected=traceRecord(data,{dtype,fan,merge,step:state.operation})
      assert.deepEqual(selected.current,state)
      assert.equal(selected.current.merged,merge&&state.operation.startsWith('eval'))
      assert.deepEqual(selected.current.stored_weight_shape,fan?[3,2]:[2,3])
    }
  }
})
test('replication selections are independent copies, leaving retained results untouched',()=>{
  const before=JSON.stringify(data)
  sensitivityRecord(data).rows[0].actual=99
  traceRecord(data).current.logical_weight[0][0]=99
  assert.equal(JSON.stringify(data),before)
})
test('unrecorded replication choices fail without substituting another condition',()=>{
  assert.throws(()=>traceRecord(data,{dtype:'float16'}),/unsupported_dtype/)
  assert.throws(()=>traceRecord(data,{step:'optimizer_step'}),/unsupported_recorded_step/)
  assert.throws(()=>traceRecord(data,{merge:'true'}),/invalid_case_flag/)
  assert.throws(()=>sensitivityRecord(data,{reference:'best'}),/unsupported_reference/)
})
test('small real discrepancies stay nonzero in the display format',()=>{
  for(const value of [4.440892098500626e-16,1.1920928955078125e-7,-5.960464477539063e-8]){
    assert.notEqual(Number(displayValue(value)),0)
    assert.ok(Math.abs(Number(displayValue(value))-value)<=Math.abs(value)*1e-6)
  }
  assert.equal(displayValue(0),'0');assert.throws(()=>displayValue(NaN),/invalid_numeric_record/)
})
