import { readInput, skippedInputs } from './support/sparse-inputs.mjs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import test from 'node:test'
import data from '../docs/.vitepress/theme/data/capability-project-examples.json' with {type:'json'}
import {outcomeView,retentionView,retentionText,answerText,cellNames} from '../docs/.vitepress/theme/utils/capability-project.mjs'
const sparse=skippedInputs([...data.sources.map(s=>s.path),'labs/122-capability-project/results/generation-stage-v1/scored'],p=>p.endsWith('.json') || p.endsWith('.jsonl'))
const bytes=p=>readInput(p,sparse)
const read=p=>JSON.parse(bytes(p))
const root='labs/122-capability-project/results/generation-stage-v1/scored'
test('capability viewer binds byte-identical saved sources',()=>{
  for(const s of data.sources){const b=bytes(s.path);assert.equal(b.length,s.bytes);assert.equal(crypto.createHash('sha256').update(b).digest('hex'),s.sha256)}
})
test('all fourteen result views use content NLL and complete actual score denominators',()=>{
  const source=read(root+'/report.json')
  for(const model of data.model_order)for(const split of ['validation','confirmation']){
    const v=outcomeView(data,model,split)
    for(const [key,m,role] of [['newBase','base','new'],['newResult',model,'new'],['oldBase','base','old'],['oldResult',model,'old']]){
      const original=source.results[m][`cpu-${role}-${split}`]
      assert.deepEqual(v[key].generation,original.generation)
      assert.equal(v[key].teacher_forced.content_mean_nll,original.teacher_forced.content_mean_nll)
      assert.equal(v[key].generation.counts.correct,0)
      assert.equal(Object.values(v[key].generation.counts).reduce((a,b)=>a+b,0),role==='new'?40:16)
    }
  }
})
test('all 560 displayed old outputs are exact projections of original saved records',()=>{
  let n=0
  for(const model of data.model_order)for(const split of ['train','validation','confirmation']){
    const role=`cpu-old-${split}`,original=bytes(`${root}/${model}/${role}.jsonl`).toString('utf8').trim().split('\n').map(JSON.parse)
    assert.equal(data.old_records[model][role].length,original.length)
    for(const row of data.old_records[model][role]){
      const expected=original.find(r=>r.id===row.id)
      for(const k of Object.keys(row))assert.deepEqual(row[k],expected[k])
      assert.equal(data.questions[row.id].task,row.task);n++
    }
  }assert.equal(n,560)
})
test('every paired category and row preserves before/after identity, including zero cells',()=>{
  let tables=0,selected=0
  for(const model of data.model_order.filter(m=>m!=='base'))for(const split of ['train','validation','confirmation'])for(const task of ['copy','lookup']){
    const counts={}
    for(const cell of Object.keys(cellNames)){
      const v=retentionView(data,model,split,task,cell)
      counts[cell]=v.ids.length
      if(!v.ids.length){assert.equal(v.before,null);assert.equal(v.after,null);assert.equal(v.selected,null)}
      for(const id of v.ids){
        const r=retentionView(data,model,split,task,cell,id),a=r.before.score.correct,b=r.after.score.correct
        assert.equal(r.before.id,r.after.id);assert.equal(r.question.id,id)
        assert.equal(cell,a?(b?'kept':'lost'):(b?'gained':'neither'));selected++
      }
    }
    const p=retentionView(data,model,split,task).pair
    assert.equal(Object.values(counts).reduce((a,b)=>a+b,0),p.n)
    assert.equal(p.retained_among_base_correct,p.base_correct?counts.kept/p.base_correct:null);tables++
  }assert.equal(tables,36);assert.equal(selected,480)
})
test('zero denominator and unchanged total are not reported as perfect retention',()=>{
  const train=retentionView(data).pair
  assert.deepEqual([train.kept,train.lost,train.gained,train.neither],[1,1,1,21])
  assert.equal(train.accuracy_delta,0);assert.equal(retentionText(train.retained_among_base_correct),'50.0%')
  assert.match(retentionText(retentionView(data,'lora-17081','confirmation').pair.retained_among_base_correct),/不适用/)
})
test('unknown or mismatched controls cannot silently select another piece of evidence',()=>{
  assert.throws(()=>outcomeView(data,'public-Qwen'),/unknown_model/)
  assert.throws(()=>outcomeView(data,'base','train'),/unknown_split/)
  assert.throws(()=>retentionView(data,'base'),/unknown_adapted_model/)
  assert.throws(()=>retentionView(data,'lora-17081','train','sum'),/unknown_task/)
  assert.throws(()=>retentionView(data,'lora-17081','train','copy','invented'),/unknown_cell/)
  assert.throws(()=>retentionView(data,'lora-17081','train','copy','kept','not-a-row'),/row_outside_cell/)
  for(const v of [-1,2,NaN,undefined,'0'])assert.throws(()=>retentionText(v),/invalid_retention/)
})
test('instances cannot mutate original results and malformed outputs remain inspectable',()=>{
  const a=outcomeView(data);a.newResult.generation.counts.correct=40
  assert.equal(outcomeView(data).newResult.generation.counts.correct,0)
  const b=retentionView(data);b.before.sampled_ids.length=0
  assert.ok(retentionView(data).before.sampled_ids.length>0)
  assert.equal(answerText({text:'bad JSON',raw_hex:'',sampled_ids:[]}), 'bad JSON')
  assert.match(answerText({text:null,raw_hex:'ff',sampled_ids:[255]}),/HEX：ff/)
  assert.match(answerText({text:null,raw_hex:null,sampled_ids:[258,257]}),/258, 257/)
})
