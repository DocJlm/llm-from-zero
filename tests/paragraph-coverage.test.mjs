import test from 'node:test'
import assert from 'node:assert/strict'
import { readInput, skippedInputs } from './support/sparse-inputs.mjs'
import {createHash} from 'node:crypto'
import {totals,admission,policies} from '../docs/.vitepress/theme/utils/paragraph-coverage.mjs'
const sparse=skippedInputs(["docs/public/labs/paragraph-coverage/paragraph-coverage.zip"],()=>true)
const bytes=p=>readInput(p,sparse)
const digest=p=>createHash('sha256').update(bytes(p)).digest('hex')
const read=p=>JSON.parse(bytes(p))
const data=read('docs/.vitepress/theme/data/assistant-research-examples.json')
const source=read('labs/123-assistant-research/paragraphs.json')
const ev='research/first-edition-review/part17-lab123-'
const audit=read(ev+'audit.json'), index=read(ev+'bundle.json')

test('Lab123 fixed sources, current paragraphs, questions and dependency-free archive',()=>{
  assert.equal(audit.fixture,digest('labs/123-assistant-research/paragraphs.json'))
  assert.equal(source.archive,audit.execution.zip)
  assert.equal(index.sha256,digest(index.archive))
  for(const [k,v] of Object.entries(index.members))if(k!=='START.txt')assert.equal(digest(k),v)
  assert.deepEqual(Object.fromEntries(Object.values(source.documents).flat()),data.paragraphs)
  assert.equal(data.questions.length,24)
  for(const q of data.questions){
    assert.equal(q.query,source.questions[q.question_id].text)
    for(const k of policies){
      assert.deepEqual(q.policies[k].metric.required_ids,source.evaluation[q.question_id].required)
      assert.deepEqual(q.policies[k].decisions.map(d=>d.hit),source.questions[q.question_id].hits)
    }
  }
})

test('Lab123 recompute six tables, preserving applicability and two uses of one paragraph',()=>{
  for(const {split,policy,...fields} of audit.tables){
    const v=totals(data,split)
    assert.deepEqual({...v.stats[policy],mean_coverage:v.stats[policy].mean_coverage.join('/')},fields)
    assert.equal(v.changed.length,split==='all'?4:split==='confirmation'?3:1)
    assert.equal(v.ids.length,fields.once_anywhere[1])
  }
  const all=totals(data,'all')
  assert.deepEqual(all.uses.get('p01a:r2:c2').map(r=>[r.key,r.atomic,r.adjacent]),
    [['P01-direct',true,true],['P01-comparison',true,false]])
  assert.deepEqual(all.changed.map(r=>[r.key,r.found.atomic.length,r.found.adjacent.length]),
    [['P01-comparison',2,1],['P04-comparison',2,1],['P05-comparison',2,3],['P06-comparison',2,3]])
})

test('Lab123 deduplicate before counting, never attempt a new unit once stopped',()=>{
  const counts={}
  for(const q of data.questions)for(const k of policies){
    assert.equal(admission(data,q.question_id,k,0),null)
    for(const d of q.policies[k].decisions){
      counts[d.status]=(counts[d.status]||0)+1
      const r=admission(data,q.question_id,k,d.rank)
      if(d.status==='after_budget_cut'){assert.equal(r,null);continue}
      assert.equal(r.fresh,d.fresh.length)
      assert.equal(r.bytes,d.fresh_text_utf8)
      assert.equal(r.overBytes>0,d.limits.includes('max_text_utf8'))
      assert.equal(r.overCount>0,d.limits.includes('max_items'))
    }
  }
  assert.deepEqual(counts,audit.decisions)
  assert.deepEqual(admission(data,'P01-comparison','adjacent',3),
    {priorCount:6,priorBytes:949,fresh:3,bytes:256,count:9,size:1205,overCount:1,overBytes:5})
})

test('Lab123 refuse a duplicated reference, altered byte count, missing packet or unknown split',()=>{
  const bad=structuredClone(data)
  const p=bad.questions[0].policies.atomic
  p.metric.required_ids.push(p.metric.required_ids[0])
  assert.throws(()=>totals(bad,'all'),/invalid references/)
  p.metric.required_ids.pop()
  p.retained_ids.pop()
  assert.throws(()=>totals(bad,'all'),/inconsistent packet/)
  p.decisions[0].fresh_text_utf8++
  assert.throws(()=>admission(bad,bad.questions[0].question_id,'atomic',1),/UTF-8/)
  assert.throws(()=>totals(data,'none'),/unknown split/)
})
