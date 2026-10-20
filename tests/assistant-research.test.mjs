import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {selectionView,stateView} from '../docs/.vitepress/theme/utils/assistant-research.mjs'
const data=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/assistant-research-examples.json',import.meta.url)))
test('all48 viewer selections reproduce frozen evidence and intermediate byte budgets',()=>{
  for(const q of data.questions)for(const policy of ['atomic','adjacent']){
    const final=selectionView(data,q.question_id,policy,6),saved=q.policies[policy]
    assert.deepEqual(final.retained,saved.retained_ids)
    assert.equal(final.bytes,saved.usage.text_utf8)
    assert.equal(final.retained.length,saved.usage.items)
    assert.equal(final.allRequired,saved.metric.all_required)
    const source=readFileSync(saved.source.path)
    assert.equal(createHash('sha256').update(source).digest('hex'),saved.source.sha256)
    for(let step=0;step<=6;step++){
      const v=selectionView(data,q.question_id,policy,step)
      assert.ok(v.bytes<=1200&&v.retained.length<=8)
      if(v.current?.status==='after_budget_cut')assert.deepEqual(v.retained,selectionView(data,q.question_id,policy,step-1).retained)
    }
  }
  assert.equal(Object.keys(data.paragraphs).length,60)
  assert.ok(Object.keys(data.paragraphs).every(id=>!id.startsWith('hiddennote')))
})
test('P01 stop is indivisible and both budget limits remain visible',()=>{
  const before=selectionView(data,'P01-comparison','adjacent',2)
  const stopped=selectionView(data,'P01-comparison','adjacent',3)
  assert.deepEqual(stopped.retained,before.retained)
  assert.equal(stopped.bytes,949)
  assert.deepEqual(stopped.current.limits,['max_items','max_text_utf8'])
  assert.equal(stopped.current.fresh.length,3)
  assert.equal(stopped.current.fresh_text_utf8,256)
  assert.ok(selectionView(data,'P01-comparison','atomic',6).retained.includes('p01a:r2:c2'))
  assert.ok(!stopped.retained.includes('p01a:r2:c2'))
})
test('unknown questions keep null coverage; confirmation improvements do not imply model quality',()=>{
  assert.equal(selectionView(data,'P01-unanswerable','atomic').allRequired,null)
  assert.equal(selectionView(data,'P05-comparison','atomic').allRequired,false)
  assert.equal(selectionView(data,'P05-comparison','adjacent').allRequired,true)
  assert.throws(()=>selectionView(data,'P01-direct','oracle',6))
  assert.throws(()=>selectionView(data,'P01-direct','atomic',7))
})
test('all936 states survive filters with six actual attempt launches',()=>{
  assert.equal(new Set(data.states.map(r=>r.job_id)).size,936)
  for(const profile of ['all',...new Set(data.states.map(r=>r.profile))])for(const status of ['all','accepted','failed','not_attempted','rank_busy']){
    const v=stateView(data,profile,status)
    assert.equal(v.expected,936)
    assert.equal(v.attempted,4)
    assert.equal(v.launches,6)
    assert.equal(v.modelQuality,null)
    assert.deepEqual(v.counts,{accepted:2,failed:2,not_attempted:932,rank_busy:0})
    assert.ok(v.rows.every(r=>(profile==='all'||r.profile===profile)&&(status==='all'||r.state===status)))
  }
  assert.equal(stateView(data,'gpu-fp32','accepted').selected,null)
  assert.equal(stateView(data,'all','failed').rows.length,2)
  assert.throws(()=>stateView(data,'unknown'))
})
test('explicit unsupported assessment cannot rewrite saved unreviewed snapshot or become a model score',()=>{
  const row=data.states.find(r=>r.semantic_review==='unsupported')
  assert.equal(row.initial_saved_review_state,'unreviewed')
  assert.equal(row.assessment.answer_verdict,'incorrect')
  assert.equal(row.assessment.reviewer_origin,'author_control')
  assert.match(row.answer.claims[0].text,/900克/)
  assert.equal(row.selected_attempt,2)
  assert.equal(row.attempts[0].registered_model_run,false)
  const selected=stateView(data,'all','accepted',row.job_id).selected
  assert.equal(selected,row)
})
