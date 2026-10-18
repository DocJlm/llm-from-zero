import fs from 'node:fs'
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import { parse, compileScript, compileTemplate } from '@vue/compiler-sfc'
import { jointExample, clocksExample, attentionExample, latentExample, conditionalExample, denominatorExample, teachingRecord } from '../docs/.vitepress/theme/utils/video-generation.mjs'

const output='research/video-generation-interaction-calculations-v1.json'
assert.ok(!fs.existsSync(output))
const identity = path => {const b=fs.readFileSync(path);return {path,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')}}
const report={scope:'new six-widget calculations and Vue compilation; old experiments not rerun',checks:[],passed:false}
const close=(a,b) => assert.ok(Math.abs(a-b)<1e-10,`${a} != ${b}`)
const frac=s => typeof s==='number'?s:s.includes('/')?Number(s.split('/')[0])/Number(s.split('/')[1]):Number(s)
try {
  const fixture=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/video-generation-examples.json'))
  for(const row of fixture.sources)assert.deepEqual(identity(row.path),row)
  const expected=fixture.A_expected
  for(const p of [0,.15,.5,.8,1]){
    const shared=jointExample({p,policy:'shared'}), independent=jointExample({p,policy:'independent'})
    close(shared.total_probability,1);close(independent.total_probability,1)
    close(shared.valid_probability,1);close(independent.valid_probability,p**4+(1-p)**4)
    for(let j=0;j<4;j++){close(independent.marginals[j].high_probability,p);close(shared.marginals[j].high_probability,p)}
  }
  close(jointExample().valid_probability,frac(expected.A01.independent_valid_probability));report.checks.push('joint probabilities and unchanged marginals, including degenerate endpoints')
  for(const level of [0,1])for(const fps of [4,8]){
    const r=clocksExample({level,fps});r.state.forEach((v,i)=>close(v,frac(expected.A02.noised_states[level][i])))
    r.media_seconds.forEach((v,i)=>close(v,i/fps));close(r.observation_span_seconds,3/fps)
  }
  for(const correlation of [0,.3,1]){const r=clocksExample({correlation});close(r.covariance.reduce((v,row,i)=>v+row[i],0),4);close(r.adjacent_difference_variance,2-2*correlation)}
  report.checks.push('two complete noise states, media timestamps and noise covariance')
  for(const frames of [4,8]){
    const r=attentionExample({frames}),index=frames===4?0:1
    assert.equal(r.full_slots,expected.A05.full_score_slots[index]);assert.equal(r.factorized_slots_sum,expected.A05.factorized_score_slots_sum[index])
  }
  const mask=attentionExample();assert.equal(mask.allowed,11);assert.deepEqual(mask.mixed,expected.A04.masked_values.map(frac))
  assert.equal(mask.full_score_bytes,13824);assert.equal(mask.factorized_score_bytes_sum,5760)
  for(const videoSlots of [1,6])for(const images of [0,3]){
    const r=attentionExample({videoSlots,images});assert.equal(r.mask.flat().reduce((a,b)=>a+b,0),videoSlots**2+images)
    for(let i=videoSlots;i<r.values.length;i++)assert.equal(r.mixed[i],r.values[i])
  }
  report.checks.push('attention slot anchors and independent-image mask boundaries')
  for(const latentFrames of [9,11,13])for(const imageCondition of [false,true])for(const cfg of [false,true]){
    const r=latentExample({latentFrames,imageCondition,cfg});assert.equal(r.output_frames,4*(latentFrames-1)+1)
    assert.equal(r.patch_weight[1],imageCondition?32:16);assert.equal(r.network_batch,cfg?2:1)
    assert.equal(r.joint_tokens,latentFrames*1350+226)
  }
  assert.equal(latentExample({resetEachChunk:true}).output_frames,34);assert.equal(latentExample().single_latent_bf16_bytes,2246400)
  report.checks.push('release shape counts, deliberate chunk error and CFG batch distinction')
  const conditional=conditionalExample();close(conditional.exact_conditional_mean,frac(expected.A06.exact_mean_b));close(conditional.reconstruction_mean,frac(expected.A06.approximate_reconstruction_mean_b))
  for(const rho of [-.9,0,.6,.9])for(const alpha of [.1,.8,.95])for(const known of [-2,0,1,2]){
    const r=conditionalExample({rho,alpha,known});close(r.exact_conditional_mean,r.score_identity_mean);assert.ok(r.posterior_variance_a>0)
    close(conditionalExample({rho,alpha,known,detach:true}).reconstruction_mean,0)
  }
  report.checks.push('Gaussian direct conditioning versus score identity and approximate/detached gradient')
  close(denominatorExample().subject_score,3/8);close(denominatorExample({aggregation:'videos'}).subject_score,7/12)
  const empty=denominatorExample({eligible:0,red:0,returned:0,success:0});assert.equal(empty.color_conditional,null);assert.equal(empty.returned_success,null);assert.equal(empty.planned_success,0)
  close(denominatorExample().color_conditional,.5);close(denominatorExample().color_coverage,.25);close(denominatorExample().planned_success,.625)
  assert.throws(()=>denominatorExample({eligible:1,red:2}),RangeError);assert.throws(()=>denominatorExample({returned:0,success:1}),RangeError)
  assert.throws(()=>conditionalExample({alpha:1}),RangeError);assert.throws(()=>jointExample({p:NaN}),RangeError)
  const record=JSON.parse(teachingRecord('denominator',{eligible:0},empty,fixture.sources));assert.equal(record.result.color_conditional,null);assert.equal(record.schema,'lab112-video-teaching-v1')
  report.checks.push('coverage, empty denominators, impossible input rejection and lossless JSON record')
  const path='docs/.vitepress/theme/components/VideoGenerationLab.vue', source=fs.readFileSync(path,'utf8')
  const parsed=parse(source,{filename:path});assert.deepEqual(parsed.errors,[])
  const script=compileScript(parsed.descriptor,{id:'video-generation-lab'})
  const template=compileTemplate({source:parsed.descriptor.template.content,filename:path,id:'video-generation-lab',compilerOptions:{bindingMetadata:script.bindings}})
  assert.deepEqual(template.errors,[]);report.checks.push('Vue SFC script/template compilation')
  report.passed=true
} catch(error){report.error=String(error.stack);process.exitCode=1}
report.files=['docs/.vitepress/theme/components/VideoGenerationLab.vue','docs/.vitepress/theme/utils/video-generation.mjs','docs/.vitepress/theme/data/video-generation-examples.json','research/reading/multimodal-video-interactions-spec-v1.md','research/check-video-generation-interactions-v1.mjs'].map(identity)
fs.writeFileSync(output,JSON.stringify(report,null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify(report))
