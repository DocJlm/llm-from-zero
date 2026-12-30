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

test('the PPO case keeps its source identity alongside the path-edited copy',()=>{
  const [item]=data.archive.cases.find(c=>c.id==='saved_check_path').evidence
  const table=fs.readFileSync('research/first-edition-review/reader-path-records-v1.json')
  const hash=b=>crypto.createHash('sha256').update(b).digest('hex')
  assert.equal(hash(table),'44be0235d9551e8d2ae8fac3d71e7a3d82ecd8e8dad6136839222327245911d7')
  const record=JSON.parse(table).records.find(r=>r.paths.includes(item.path))
  assert.equal(item.sha256,record.author)
  const note=fs.readFileSync(item.path)
  assert.equal(note.length,item.bytes)
  assert.ok([record.author,record.reader].includes(hash(note)))
  assert.match(note.toString('utf8'),/ValueError/)
  const lesson=fs.readFileSync('docs/zh-cn/labs/failure-evidence.md','utf8')
  for(const id of [record.author,record.reader]) assert.ok(lesson.includes(id.slice(0,12)))
})

const precision=JSON.parse(fs.readFileSync('research/first-edition-review/part17-lab119-precision.json'))
const display=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/failure-intervals-v2.json'))
test('level-specific intervals retain 33 independent checks and their generating sources',()=>{
  assert.equal(display.precision_audit_sha256,crypto.createHash('sha256').update(fs.readFileSync('research/first-edition-review/part17-lab119-precision.json')).digest('hex'))
  assert.equal(display.entry_sha256,crypto.createHash('sha256').update(fs.readFileSync('labs/119-failure-evidence/interpret_v2.py')).digest('hex'))
  assert.equal(display.core_sha256,data.report.sources.script_sha256)
  assert.deepEqual(display.views.map(v=>v.alpha),[0.05,0.1,0.01])
  assert.deepEqual(display.views[0].cases.slice(0,5),data.report.cases)
  for(const view of display.views){
    const runs=Object.values(precision.runs).filter(r=>r.alpha===view.alpha)
    assert.deepEqual(view.inputs,runs.map(r=>r.source_sha256))
    assert.deepEqual(view.reports,runs.map(r=>r.report_sha256))
    assert.equal(view.cases.length,11)
    assert.equal(new Set(view.cases.map(r=>r.id)).size,11)
    for(const row of runs.flatMap(r=>r.rows)){
      const c=intervalRecord({report:view},row.id)
      assert.deepEqual([c.zero_test.interval_level,c.equivalence_test.interval_level],[1-view.alpha,1-2*view.alpha])
      assert.deepEqual([c.zero_test.interval,c.equivalence_test.interval],row.intervals)
      assert.deepEqual([c.zero_test.reject,c.equivalence_test.reject_union_null],row.decisions)
    }
  }
})
test('four displayed decimals cannot settle the two sides of the equivalence boundary',()=>{
  const report=display.views[0]
  for(const [prefix,end] of [['',1],['mirror_',0]]){
    const pair=['inside','outside'].map(id=>intervalRecord({report},prefix+id).equivalence_test)
    assert.deepEqual(pair.map(t=>Math.abs(t.interval[end]).toFixed(4)),['0.2000','0.2000'])
    assert.deepEqual(pair.map(t=>t.reject_union_null),[true,false])
  }
  assert.equal(intervalRecord({report},'zero_guard').zero_test.reject,null)
  assert.equal(intervalRecord({report},'equivalence_guard').equivalence_test.reject_union_null,null)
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
