import test from 'node:test'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {readInput,skippedInputs} from './support/sparse-inputs.mjs'
import {timeRange,releaseView,packetView,variants,evidenceKinds} from '../docs/.vitepress/theme/utils/record-evidence.mjs'

const read=file=>JSON.parse(readFileSync(file))
const archive='docs/public/labs/record-evidence/record-evidence.zip'
const skipped=skippedInputs([archive], path=>path===archive)
const digest=file=>createHash('sha256').update(readInput(file,skipped)).digest('hex')
const data=read('docs/.vitepress/theme/data/record-evidence.json')
const resource=read('labs/120-research-records/author-resources-v1.json')
const audit=read('research/first-edition-review/part17-lab120-audit.json')
const original=read('docs/.vitepress/theme/data/research-records-examples.json')

test('record supplement still refers to the tested source files and reader ZIP',()=>{
  assert.equal(digest('research/first-edition-review/part17-lab120-audit.json'),data.audit_sha256)
  assert.equal(digest(archive),data.archive_sha256)
  assert.equal(read('research/first-edition-review/part17-lab120-offline.json').data,digest('docs/.vitepress/theme/data/record-evidence.json'))
  assert.deepEqual(original.resource_states[0].fixture,resource)
  for(const [name,h] of Object.entries(data.sources))assert.equal(digest(name),h,name)
  for(const sample of audit.timeline.examples)assert.deepEqual(sample,data.samples[sample.second-150])
})
test('both evidence types produce identical counts but different completeness for every time',()=>{
  assert.equal(data.samples.length,31)
  for(let t=150;t<=180;t++)for(const kind of evidenceKinds){
    const v=releaseView(data,resource,t,kind)
    const known=kind==='release_confirmed'
    const r=v.record
    assert.equal(v.confirmed,known)
    assert.equal(v.rows.length,6)
    const c=v.rows.find(row=>row.attempt==='C')
    assert.deepEqual([c.stop,c.open,c.end,c.last_observed],[t,!known,known?t:null,known?null:t])
    const counts=new Set()
    let sum=0,device=0
    for(const row of v.rows){
      assert.ok(row.status!=='planned')
      assert.equal(row.stop,row.attempt==='C'?t:resource.segments.find(s=>s.id===row.id).end)
      for(let i=row.start;i<row.stop;i++){
        counts.add(i)
        sum++
        if(row.device_class==='GPU-A')device+=row.devices
      }
      assert.ok(Math.abs(parseFloat(row.bar.left)*2.6-row.start-20)<1e-9)
      assert.ok(Math.abs(parseFloat(row.bar.width)*2.6-(row.stop-row.start))<1e-9)
    }
    assert.deepEqual([device,counts.size,sum],[r.gpu_a.known_device_seconds,r.union_seconds,r.sum_seconds])
    assert.deepEqual(r.intervals,t===180?[[-20,240]]:[[-20,Math.max(160,t)],[180,240]])
    assert.deepEqual(v.bands,r.intervals.map(([a,b])=>timeRange(a,b)))
    assert.equal(r.uncovered_seconds,260-counts.size)
    assert.equal(r.observed_allocations_complete,known)
    assert.equal(r.gpu_a.complete_for_observed_segments,known)
    assert.deepEqual(r.planned,['planned-allocation'])
    assert.deepEqual(r.unknown_ends,known?[]:['c-allocation'])
  }
})
test('the five case results use the fresh manifest hashes, with independent name and byte checks',()=>{
  const expected=[
    [8,true,true,true],[8,false,true,true],[8,true,false,true],[7,true,false,false],[8,true,false,false]
  ]
  assert.equal(data.anchor,audit.packet.first_build_anchor)
  assert.deepEqual(variants,audit.packet.checks.map(r=>r.variant))
  for(const [i,name] of variants.entries()){
    const v=packetView(data,name)
    assert.deepEqual(v.check,audit.packet.checks[i].scope_check)
    assert.deepEqual([v.listed,...v.passes],expected[i])
    assert.equal(v.check.accepted,i===0)
  }
  assert.deepEqual(packetView(data,'substitute_name').check.extra,['another-summary.json'])
  assert.deepEqual(packetView(data,'omitted_file_and_entry').check.missing,['resource-summary.json'])
  assert.notEqual(packetView(data,variants[2]).check.manifest_sha256,original.integrity_cases[2].manifest_sha256)
})
test('refuse invalid observations and inconsistent packet verdicts without altering source data',()=>{
  const before=JSON.stringify({data,resource})
  const release=(t,kind='last_observation')=>releaseView(data,resource,t,kind)
  for(const t of [149,181,159.5,'150',NaN])assert.throws(()=>release(t),/invalid_time/)
  assert.throws(()=>release(170,'unknown'),/invalid_evidence/)
  for(const pair of [[-21,0],[0,241],[50,49],[0,NaN]])assert.throws(()=>timeRange(...pair))
  assert.throws(()=>packetView(data,'other'))
  const altered=structuredClone(data)
  altered.variants[1].check.accepted=true
  assert.throws(()=>packetView(altered,'content_only'),/verdict/)
  altered.samples[0].last_observation.end=150
  assert.throws(()=>releaseView(altered,resource,150,'last_observation'),/inconsistent_end/)
  release(151).rows[0].bar.width='0%'
  packetView(data,'substitute_name').check.extra.length=0
  assert.equal(JSON.stringify({data,resource}),before)
})
