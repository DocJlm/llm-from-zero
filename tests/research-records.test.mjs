import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import crypto from 'node:crypto'
import {integrityRecord,resourceRecord,timelinePosition} from '../docs/.vitepress/theme/utils/research-records.mjs'
const data=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/research-records-examples.json'))
const sha=b=>crypto.createHash('sha256').update(b).digest('hex')
test('record widgets retain original source identities and actual six verification outcomes',()=>{
  for(const s of data.sources){const b=fs.readFileSync(s.path);assert.equal(b.length,s.bytes);assert.equal(sha(b),s.sha256)}
  const report=JSON.parse(fs.readFileSync(data.sources[3].path))
  assert.equal(data.anchor,report.anchor_retained_before_changes)
  for(const c of data.integrity_cases){
    assert.deepEqual(c.outcomes,report.integrity_cases.find(x=>x.id===c.id).outcomes)
    const raw=fs.readFileSync(c.folder+'/inspection.json')
    assert.equal(raw.length,c.inspection.actual.bytes);assert.equal(sha(raw),c.inspection.actual.sha256)
    assert.equal(sha(fs.readFileSync(c.folder+'/manifest.json')),c.manifest_sha256)
  }
})
test('three packet states distinguish internal consistency from separately retained identity',()=>{
  assert.deepEqual(data.integrity_cases.map(c=>['internal_only','prior_anchor'].map(basis=>integrityRecord(data,{state:c.id,basis}).outcome.accepted)),[[true,true],[false,false],[true,false]])
  const changed=integrityRecord(data,{state:'changed_file'}).packet,rewritten=integrityRecord(data,{state:'changed_file_and_manifest'}).packet
  assert.equal(changed.manifest_sha256,data.anchor)
  assert.notEqual(changed.inspection.actual.sha256,changed.inspection.listed.sha256)
  assert.equal(rewritten.inspection.actual.sha256,rewritten.inspection.listed.sha256)
  assert.notEqual(rewritten.manifest_sha256,data.anchor)
})
test('selection copies remain independent and reject unknown packet controls',()=>{
  const r=integrityRecord(data);r.packet.outcomes[0].accepted=false
  assert.equal(integrityRecord(data).outcome.accepted,true)
  assert.throws(()=>integrityRecord(data,{state:'missing'}))
  assert.throws(()=>integrityRecord(data,{basis:'inferred'}))
})
test('author resource states retain class-specific totals and unknown versus observed endings',()=>{
  const a=resourceRecord(data),b=resourceRecord(data,'authored_confirmed_end_170')
  assert.equal(a.summary.provenance,'author_assumptions_not_observed_hardware_or_model_runs')
  assert.deepEqual(Object.values(a.summary.per_device_class).map(v=>v.known_device_seconds),[80,480,60])
  assert.deepEqual(Object.values(b.summary.per_device_class).map(v=>v.known_device_seconds),[80,520,60])
  assert.deepEqual([a.summary.observed_union.seconds,a.summary.observed_envelope_seconds,a.summary.sum_segment_observed_seconds],[240,260,350])
  assert.deepEqual([b.summary.observed_union.seconds,b.summary.observed_envelope_seconds,b.summary.sum_segment_observed_seconds],[250,260,370])
  assert.equal(a.rows.find(r=>r.attempt==='C').stop,150);assert.equal(a.rows.find(r=>r.attempt==='C').lowerBound,true)
  assert.equal(b.rows.find(r=>r.attempt==='C').stop,170);assert.equal(b.rows.find(r=>r.attempt==='C').lowerBound,false)
  assert.equal(a.planned.length,1);assert.equal(a.planned[0].start,null)
  assert.equal(a.summary.money,null);assert.equal(b.summary.energy,null)
})
test('timeline preserves negative start and common scale without silently drawing unknown tail',()=>{
  assert.equal(timelinePosition(-20),118);assert.equal(timelinePosition(240),612)
  const r=resourceRecord(data)
  assert.equal(r.rows.length,6);assert.equal(r.rows[0].start,-20)
  for(const row of r.rows)assert.ok(timelinePosition(row.start)<=timelinePosition(row.stop))
  for(const v of [NaN,Infinity,-21,241,'0'])assert.throws(()=>timelinePosition(v))
  const altered=structuredClone(data);altered.resource_states[0].fixture.segments[0].start=-100
  assert.throws(()=>resourceRecord(altered))
})
test('resource state copies preserve original archive and cannot imply a new execution',()=>{
  const r=resourceRecord(data);r.rows[0].start=123;r.summary.per_device_class['GPU-A'].known_device_seconds=0
  assert.equal(resourceRecord(data).rows[0].start,-20)
  assert.equal(resourceRecord(data).summary.per_device_class['GPU-A'].known_device_seconds,480)
  assert.equal(resourceRecord(data).summary.model_executed,false)
  assert.equal(data.archive_spec.provenance,'archived_lab119_execution_not_rerun')
  assert.throws(()=>resourceRecord(data,'observed_gpu_benchmark'))
})
