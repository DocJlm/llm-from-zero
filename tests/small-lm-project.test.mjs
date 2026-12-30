import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import test from 'node:test'
import examples from '../docs/.vitepress/theme/data/small-lm-project-examples.json' with {type:'json'}
import {materialRecord,generationRecord,tokenLabel,tokenHex,probabilityText} from '../docs/.vitepress/theme/utils/small-lm-project.mjs'
import {readInput,skippedInputs} from './support/sparse-inputs.mjs'
const sparse=skippedInputs(examples.sources.map(v=>v.path),()=>true)
const read=p=>JSON.parse(readInput(p,sparse))
const sha=b=>crypto.createHash('sha256').update(b).digest('hex')
test('small LM viewer retains byte-identical declared evidence sources',()=>{
  for(const source of examples.sources){
    const raw=readInput(source.path,sparse)
    assert.equal(raw.length,source.bytes);assert.equal(sha(raw),source.sha256)
  }
})
test('both material views correspond to their independent reconstruction and real stop decision',()=>{
  const author=read('labs/121-small-lm-project/results/data-stage-v2/prepared/report.json')
  const publicData=read('research/small-lm-project-public-intake-v1/prepared-summary.json')
  const decision=read('research/small-lm-project-public-intake-v1/study-material.json')
  for(const [id,source] of [['author',author],['public',publicData]]){
    const view=materialRecord(examples,id)
    assert.deepEqual(view.statistics,source.statistics)
    assert.deepEqual(view.exact_groups,source.audit.exact_groups)
    assert.deepEqual(view.cross_split_quarantined_ids,source.audit.cross_split_quarantined_ids)
    assert.equal(view.raw_records,source.raw_records)
    assert.equal(view.copies_removed,view.statistics['train-retain'].documents-view.statistics['train-dedup'].documents)
  }
  assert.equal(materialRecord(examples,'public').arms_identical,decision.arms_identical_token_streams)
  assert.equal(decision.effect_comparison_enabled,false)
  assert.equal(materialRecord(examples,'author').arms_identical,false)
})
test('eight complete output bytes and their first UTF8 errors remain unchanged',()=>{
  assert.equal(examples.samples.length,8)
  for(const sample of examples.samples){
    const base=`labs/121-small-lm-project/results/generation-v1/${sample.condition}/${sample.id}`
    const original=read(base+'.json'),bytes=fs.readFileSync(base+'.bin')
    assert.equal(sample.raw_hex,bytes.toString('hex'));assert.equal(sample.raw_sha256,sha(bytes))
    assert.deepEqual(sample.utf8,{valid_utf8:original.utf8.valid_utf8,decode_error:original.utf8.decode_error})
    assert.equal(sample.utf8.valid_utf8,false);assert.equal(sample.stop_reason,'step_budget')
    assert.equal(sample.generated_byte_count,32)
    assert.throws(()=>new TextDecoder('utf-8',{fatal:true}).decode(bytes))
    const view=generationRecord(examples,{condition:sample.condition,prompt:sample.id})
    assert.deepEqual(view.fullOutput.filter(x=>x.firstError).map(x=>x.index),
      Array.from({length:original.utf8.decode_error.end-original.utf8.decode_error.start},(_,i)=>original.utf8.decode_error.start+i))
  }
})
test('all 256 selected contexts and probabilities are a projection of actual traces',()=>{
  let steps=0
  for(const sample of examples.samples){
    const original=read(`labs/121-small-lm-project/results/generation-v1/${sample.condition}/${sample.id}.json`)
    const prompt=sample.original_prompt.replaceAll('\r\n','\n').replaceAll('\r','\n').normalize('NFC').replace(/^\n+|\n+$/g,'')
    const history=[256,...Buffer.from(prompt,'utf8')]
    for(let step=1;step<=32;step++){
      const view=generationRecord(examples,{condition:sample.condition,prompt:sample.id,step})
      const expected={...original.trace[step-1]};delete expected.first_step_unrestricted_logits
      assert.deepEqual(view.current,expected)
      assert.deepEqual(view.current.input_ids,history.slice(-sample.model_context))
      assert.equal(view.current.dropped_history_tokens,Math.max(0,history.length-sample.model_context))
      assert.equal(view.current.sampled_id,sample.sampled_ids[step-1])
      assert.ok(view.current.sampling_probability>0&&view.current.sampling_probability<1)
      assert.notEqual(view.current.sampling_probability,view.current.unrestricted_model_probability)
      assert.equal(view.fullOutput.length,32)
      history.push(view.current.sampled_id);steps++
    }
  }
  assert.equal(steps,256)
  assert.equal(generationRecord(examples,{prompt:'long-note'}).current.dropped_history_tokens,44)
})
test('step and sample controls reject unsupported selections rather than silently substitute evidence',()=>{
  for(const step of [0,33,-1,1.2,NaN,Infinity,true,'2'])assert.throws(()=>generationRecord(examples,{step}),/step_out_of_range/)
  assert.throws(()=>generationRecord(examples,{condition:'public-trained'}),/unknown_generation_sample/)
  assert.throws(()=>generationRecord(examples,{prompt:'chosen-best'}),/unknown_generation_sample/)
  assert.throws(()=>materialRecord(examples,'invented'),/unknown_material/)
})
test('viewer selections cannot mutate the stored cases or another instance',()=>{
  const first=materialRecord(examples);first.statistics['train-retain'].documents=0
  assert.equal(materialRecord(examples).statistics['train-retain'].documents,22)
  const trace=generationRecord(examples);trace.current.input_ids.push(999);trace.sample.utf8.decode_error.start=100
  assert.deepEqual(generationRecord(examples).current.input_ids,[256])
  assert.equal(generationRecord(examples).sample.utf8.decode_error.start,8)
})
test('byte labels preserve special IDs and probability formatting does not turn them into text',()=>{
  assert.equal(tokenLabel(256),'BOS');assert.equal(tokenLabel(257),'EOS');assert.equal(tokenLabel(258),'PAD')
  assert.equal(tokenLabel(228),'228');assert.equal(tokenHex(228),'E4');assert.equal(tokenHex(256),'特殊编号')
  for(const value of [-1,259,1.5,'65'])assert.throws(()=>tokenLabel(value),/invalid_token_id/)
  assert.equal(probabilityText(.0039),'0.00390000')
  for(const value of [NaN,Infinity,-.01,1.01])assert.throws(()=>probabilityText(value),/invalid_probability/)
})
