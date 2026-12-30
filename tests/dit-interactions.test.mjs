import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { readInput, skippedInputs } from './support/sparse-inputs.mjs'
import crypto from 'node:crypto'
import { patchOrder, positionAttention, modulation, scalarGradient, modelBudget, cfgAndSampling, teachingRecord } from '../docs/.vitepress/theme/utils/dit.mjs'

const saved = JSON.parse(fs.readFileSync(new URL('../docs/.vitepress/theme/data/dit-examples.json', import.meta.url)))
const near = (a,b,tolerance=1e-11) => assert.ok(Math.abs(a-b)<tolerance, `${a} != ${b}`)
const fraction = s => { const [a,b='1']=s.split('/'); return Number(a)/Number(b) }

test('frozen source identities and exported model parameter sums', () => {
  const sparse = skippedInputs(saved.sources.map(v => v.path), () => true)
  for (const row of saved.sources) { const b=readInput(row.path,sparse); assert.equal(b.length,row.bytes); assert.equal(crypto.createHash('sha256').update(b).digest('hex'),row.sha256) }
  const layout=JSON.parse(fs.readFileSync('labs/110-diffusion-transformer/b-layout-v1.json'))
  assert.equal(saved.models.length,7)
  for(const m of saved.models){const r=layout.models.find(x=>x.id===m.id);assert.equal(m.parameters,r.layout.variables.filter(v=>v.trainable).reduce((s,v)=>s+v.shape.reduce((a,b)=>a*b,1),0));assert.equal(m.MACs,r.layout.principal_forward_macs_per_sample)}
})
test('patch inverse covers every coordinate and exposes wrong channel ordering', () => {
  for(const p of [1,2,4])for(let selected=0;selected<(4/p)**2;selected++){
    const r=patchOrder({patch:p,selected});assert.deepEqual(r.restored,r.input);assert.equal(r.tokens*r.raw_patch_width,32)
  }
  const wrong=patchOrder({wrongOrder:true});assert.equal(wrong.restored[0][0][1],100);assert.equal(wrong.mismatches,24)
  assert.equal(patchOrder({patch:1,wrongOrder:true}).mismatches,0)
  assert.equal(patchOrder({patch:4,wrongOrder:true}).mismatches,30)
  assert.deepEqual(wrong.selected.output_uvc,[0,100,1,101,4,104,5,105])
})
test('position-free attention matches direct one-hot logits and all rows normalize', () => {
  const r=positionAttention({position:false});const diagonal=Math.exp(.5)/(Math.exp(.5)+3),other=1/(Math.exp(.5)+3)
  for(let i=0;i<4;i++)for(let j=0;j<4;j++)near(r.weights[i][j],i===j?diagonal:other)
  for(const focus of [.25,1,3])for(const permutation of ['none','paired','reassign'])for(const position of [false,true]){
    const r=positionAttention({focus,permutation,position});for(const row of r.weights){near(row.reduce((a,b)=>a+b,0),1);assert.ok(row.every(v=>v>0&&v<1))}
  }
})
test('paired position permutation preserves original-ID outputs; reassignment can change them', () => {
  for(const position of [true,false]){
    const reference=positionAttention({position}).outputs_by_original_id
    for(const permutation of ['paired','reassign']){
      const other=positionAttention({position,permutation}).outputs_by_original_id
      const error=reference.flat().reduce((s,v,i)=>s+Math.abs(v-other.flat()[i]),0)
      if(position&&permutation==='reassign')assert.ok(error>.01);else near(error,0)
    }
  }
})
test('positionwise modulation broadcasts factors while zero gates keep their derivative', () => {
  const r=modulation({epsilon:0});assert.deepEqual(r.rows.map(x=>x.normalized),[[-1,1],[-1,1]])
  assert.deepEqual(r.rows.map(x=>x.output),[[.125,3],[1.125,6]])
  assert.deepEqual(r.summed_output_gate_gradient,[-3.5,-1])
  const zero=modulation({gate0:0,gate1:0});assert.deepEqual(zero.rows.map(x=>x.output),[[1,3],[2,6]])
  assert.ok(zero.summed_output_gate_gradient.every(x=>x!==0))
  for(const row of modulation({scale0:-1,shift0:1.25}).rows)assert.equal(row.modulated[0],1.25)
  const eps=modulation({epsilon:1e-6});assert.notEqual(eps.rows[0].normalized[0],-1)
})
test('scalar UI trajectory matches saved independent rational exercise and nonzero controls', () => {
  const reference=JSON.parse(fs.readFileSync('research/dit-answers-check-v1.json')).checks[2].result.trace
  const actual=scalarGradient().trace
  reference.forEach((r,i)=>{near(actual[i].prediction,fraction(r.y));r.gradients.forEach((x,j)=>near(actual[i].gradients[j],fraction(x)))})
  assert.ok(scalarGradient({head:.25}).trace[0].gradients[2] === 0)
  assert.notEqual(scalarGradient({head:.25}).trace[0].gradients[1],0)
  assert.notEqual(scalarGradient({head:.25,gate:.25}).trace[0].gradients[2],0)
  for(const head of [0,.25])for(const gate of [0,.25])for(const rate of [.05,.1,.25])assert.ok(scalarGradient({head,gate,rate,steps:6}).trace.flatMap(r=>[...r.parameters,...r.gradients,...r.next,r.loss]).every(Number.isFinite))
})
test('actual B models preserve budget alias and distinguish parameters from matrix cost', () => {
  const results=saved.models.map(m=>modelBudget(m,saved.models[0]))
  assert.deepEqual(results.map(r=>r.equal_principal_budget_updates),[4000,926,14403,29503,2018,1026,1891])
  assert.ok(results[1].parameter_ratio<1&&results[1].MAC_ratio>4)
  for(const r of results){assert.ok(r.unused_budget_per_global_sample>=0&&r.unused_budget_per_global_sample<r.MACs);assert.equal(r.actual_time,null);assert.equal(r.actual_peak_memory,null)}
})
test('the author wrapper keeps the fourth conditional noise channel for every selectable scale', () => {
  for (let i = 0; i <= 20; i++) {
    const scale = i / 4
    const compare = cfgAndSampling({ scale, channels: 4 })
    const manual = cfgAndSampling({ scale, channels: 4, entry: 'always-two' })
    assert.equal(compare.algebraic_mix[3], -2 + 6 * scale)
    assert.equal(compare.guided_channels, scale < 1 ? null : scale === 1 ? 0 : 3)
    assert.deepEqual(compare.effective_noise, cfgAndSampling({ scale, channels: 3 }).effective_noise)
    if (scale >= 1) assert.equal(compare.effective_noise[3], 4)
    assert.equal(manual.guided_channels, 4)
    assert.deepEqual(manual.effective_noise, compare.algebraic_mix)
  }
})
test('CFG channel algebra is separate from the actual author single-branch decision', () => {
  const baseline=cfgAndSampling();assert.deepEqual(baseline.effective_noise,[1.5,-3.5,4,4])
  assert.deepEqual(cfgAndSampling({channels:4}).algebraic_mix,[1.5,-3.5,4,7])
  for(const scale of [0,.5,.999999]){
    const rejected=cfgAndSampling({scale});assert.equal(rejected.valid_execution,false);assert.equal(rejected.branches,null);assert.equal(rejected.effective_noise,null)
    for(const field of ['rounds','actual_images','extra_images','network_calls','branch_sample_evaluations'])assert.equal(rejected[field],null)
    assert.match(rejected.rejection_reason,/cfg_scale >= 1/)
  }
  const zero=cfgAndSampling({scale:0});assert.deepEqual(zero.algebraic_mix,[0,1,1,4])
  assert.equal(cfgAndSampling({scale:1}).branches,1);assert.equal(cfgAndSampling({scale:1.000001}).branches,2)
  assert.deepEqual(cfgAndSampling({scale:0,channels:4,entry:'always-two'}).effective_noise,[0,1,1,-2])
  for(const entry of ['author-ddp','always-two'])assert.deepEqual(cfgAndSampling({scale:1,entry}).effective_noise,[1,-2,3,4])
})
test('sampling tail and API/branch-sample units remain separate over all selectable sizes', () => {
  const r=cfgAndSampling();assert.equal(r.actual_images,64);assert.equal(r.extra_images,14);assert.equal(r.network_calls,2000);assert.equal(r.branch_sample_evaluations,32000)
  for(const images of [50,70,1024,50000])for(const world of [1,2,4])for(const batch of [8,16])for(const steps of [50,250,1000])for(const scale of [0,1,1.5])for(const entry of ['author-ddp','always-two']){
    const r=cfgAndSampling({images,world,batch,steps,scale,entry})
    if(entry==='author-ddp'&&scale<1){assert.equal(r.valid_execution,false);assert.equal(r.network_calls,null);continue}
    assert.equal(r.valid_execution,true);assert.ok(r.actual_images>=images&&r.extra_images<world*batch)
    const batchesPerRank=Math.ceil(images/world/batch);assert.equal(r.network_calls,batchesPerRank*world*steps)
    assert.equal(r.branch_sample_evaluations,r.network_calls*batch*r.branches)
  }
  assert.equal(cfgAndSampling({images:50000,batch:16}).actual_images,50048)
})
test('invalid inputs are rejected and copied records retain full values and evidence scope', () => {
  for(const run of [()=>patchOrder({patch:3}),()=>patchOrder({selected:4}),()=>positionAttention({focus:NaN}),()=>positionAttention({permutation:'bad'}),()=>modulation({epsilon:-1}),()=>scalarGradient({steps:0}),()=>cfgAndSampling({world:3}),()=>cfgAndSampling({images:1.5})])assert.throws(run)
  const result=positionAttention(),text=teachingRecord('attention',{position:true},result,saved.sources),record=JSON.parse(text)
  assert.deepEqual(record.result,result);assert.equal(record.sources.length,8);assert.equal(record.model_runs,0);assert.equal(record.real_image_metrics,null)
})
