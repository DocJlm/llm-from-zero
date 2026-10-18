import fs from 'node:fs'
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import {parse,compileScript,compileTemplate} from '@vue/compiler-sfc'
import {representationExample as rep,vocabularyExample as vocab,attentionExample as attention,samplingExample as sampling,reductionExample as reduction,evaluationExample as evaluation,teachingRecord} from '../docs/.vitepress/theme/utils/unified-multimodal.mjs'
const out='research/unified-interaction-calculations-v1.json'
assert.ok(!fs.existsSync(out))
const identity=path=>{const b=fs.readFileSync(path);return {path,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')}}
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-10,a+' != '+b)
const number=x=>typeof x==='number'?x:x.includes('/')?Number(x.split('/')[0])/Number(x.split('/')[1]):Number(x)
const report={scope:'original six-widget finite calculations, existing source identity and Vue compilation only',checks:[],passed:false}
try{
  const saved=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/unified-multimodal-examples.json'))
  for(const source of saved.sources)assert.deepEqual(identity(source.path),source)
  const e=saved.exercise_anchors
  for(const p of [0,.05,.25,.5,.75,.95,1]){
    const mean=rep({p}),map=rep({p,policy:'map'}),dist=rep({p,policy:'distribution'})
    close(mean.expected_MSE,4*p*(1-p));close(map.expected_MSE,4*Math.min(p,1-p))
    close(dist.expected_MSE,8*p*(1-p));close(dist.original_hit_probability,p*p+(1-p)**2)
    close(map.original_hit_probability,Math.max(p,1-p));close(mean.original_hit_probability,p===0||p===1?1:0)
    assert.deepEqual(mean.encoding,[1,1]);assert.equal(mean.question_success,1)
  }
  close(rep().expected_MSE,number(e.E01_representation.minimum_MSE))
  close(rep({policy:'distribution'}).original_hit_probability,number(e.E01_representation.independent_sample_hit))
  assert.equal(rep({p:0,policy:'distribution',observed:'A'}).displayed_probability,0)
  report.checks.push('representation: independent risks, MAP/distribution, exact-match endpoints and zero-probability display')
  for(const boost of [-3,-1,0,1,3])for(const target of [0,1,2]){
    const full=vocab({boost,target}),within=vocab({boost,target,restricted:true})
    close(full.joint_CE,full.type_CE+full.image_CE);close(full.joint.reduce((a,b)=>a+b,0),1)
    close(within.active.reduce((a,b)=>a+b,0),1);close(within.gradients.reduce((a,b)=>a+b,0),0)
    close(full.target_probability,full.image_mass*within.target_probability)
    within.active.forEach((v,i)=>close(v,vocab({target,restricted:true}).active[i]))
    assert.deepEqual(within.gradients.slice(0,2),[0,0]);assert.equal(full.joint_target,[3,4,2][target])
  }
  close(vocab().joint_CE,e.E02_vocabulary.joint_CE);close(vocab().image_CE,e.E02_vocabulary.image_CE)
  report.checks.push('vocabulary: anchors, mappings, loss decomposition and invariant image proportions')
  for(const future of [0,1,7,10]){
    const normal=attention({future}),bad=attention({rule:'merged',future}),causal=attention({rule:'causal',future})
    assert.equal(normal.allowed,93);assert.equal(causal.allowed,91);assert.equal(bad.allowed,97)
    assert.deepEqual(bad.extra,e.E03_attention.extra_cells)
    assert.deepEqual(normal.selected_keys,[0,1,2,3,4]);close(normal.A0_after_two_layers,0)
    close(bad.A0_after_two_layers,future/35)
    assert.equal(bad.future_to_A0_two_layers,true);assert.equal(normal.future_to_A0_two_layers,false)
  }
  assert.deepEqual(attention({query:8}).selected_keys,[0,1,2,3,4,5,6,7,8,9])
  report.checks.push('attention: exact masks and independent two-layer u/35 route, including zero-valued future')
  for(const prior of [0,.25,.5,2/3,1])for(const firstMask of [0,.25,1])for(const secondMask of [0,2/3,1]){
    const r=sampling({prior,firstMask,secondMask}),m=1-(1-firstMask)*(1-secondMask)
    close(r.mask_probability,m)
    if(m===0)assert.equal(r.posterior,null)
    else{close(r.posterior.reduce((a,b)=>a+b,0),1);close(r.posterior[2],firstMask/m)}
    if(m===0||prior===0)assert.equal(r.given_original_A,null)
    else close(r.given_original_A.reduce((a,b)=>a+b,0),1)
  }
  sampling().posterior.forEach((v,i)=>close(v,[4/9,2/9,1/3][i]))
  sampling().given_original_A.forEach((v,i)=>close(v,[2/3,0,1/3][i]))
  assert.deepEqual(sampling().masked_positions,[]);assert.deepEqual(sampling({tie:false}).masked_positions,[0])
  assert.deepEqual(sampling({remask:'stable'}).next_work,['M','B','A','B'])
  close(sampling().class_probabilities[0],16/17);close(sampling({temperature:2}).class_probabilities[0],4/5)
  close(sampling({guidance:0}).class_probabilities[0],.5)
  report.checks.push('sampling: posterior grid, zero conditioning events, ties, alternate rule and CFG')
  for(const theta of [-1,0,.5,1])for(const firstCount of [1,2,3]){
    const expected=2*theta+.5
    for(const method of ['global','rank','micro']){const r=reduction({theta,firstCount,method});close(r.active_gradient,expected);close(r.absolute_error,0)}
    if(firstCount===2)close(reduction({theta,firstCount}).active_gradient,expected)
  }
  close(reduction().active_gradient,0);close(reduction().global_gradient,1.5)
  for(const taskP of [.05,.25,.75,.95])reduction({taskP}).task_effective_weights.forEach(v=>close(v,.5))
  assert.equal(reduction({taskP:0}).task_loss_coefficients,null);assert.equal(reduction({taskP:1}).task_loss_coefficients,null)
  report.checks.push('reduction: all rank splits, balanced coincidence, global/micro gradients and absent task')
  const initial=evaluation();close(initial.accuracy_all,2/3);close(initial.accuracy_parseable,.8)
  assert.equal(initial.joint,0);close(initial.product_of_marginals,.25)
  for(const colorA of ['red','blue'])for(const answerA of ['red','blue'])for(const colorB of ['red','blue'])for(const answerB of ['red','blue']){
    const r=evaluation({colorA,answerA,colorB,answerB})
    close(r.G,((colorA==='red'?1:0)+(colorB==='blue'?1:0))/2)
    close(r.Q,((answerA===colorA?1:0)+(answerB===colorB?1:0))/2)
    close(r.joint,((colorA==='red'&&answerA===colorA?1:0)+(colorB==='blue'&&answerB===colorB?1:0))/2)
  }
  const empty=evaluation({returned:0,parsed:0,correct:0})
  assert.equal(empty.accuracy_parseable,null);assert.equal(empty.accuracy_all,0);assert.equal(empty.missing,96)
  assert.equal(initial.nominal_KV_single_device_MiB,231)
  assert.equal(evaluation({replicas:4}).nominal_KV_single_device_MiB,231)
  assert.equal(evaluation({replicas:4}).nominal_KV_all_replicas_MiB,924)
  assert.equal(evaluation({branches:1}).nominal_KV_single_device_MiB,115.5)
  assert.throws(()=>evaluation({returned:0}),RangeError);assert.throws(()=>evaluation({correct:81}),RangeError)
  assert.throws(()=>rep({p:NaN}),RangeError);assert.throws(()=>vocab({target:3}),RangeError)
  assert.throws(()=>attention({rule:'unknown'}),RangeError);assert.throws(()=>sampling({temperature:0}),RangeError)
  assert.throws(()=>reduction({firstCount:0}),RangeError)
  const record=JSON.parse(teachingRecord('evaluation',{returned:0,parsed:0,correct:0},empty,saved.sources))
  assert.equal(record.result.accuracy_parseable,null);assert.equal(record.schema,'lab113-unified-teaching-v1')
  report.checks.push('evaluation: full color grid, coverage/null, invalid inputs, replica memory and JSON precision')
  const filename='docs/.vitepress/theme/components/UnifiedMultimodalLab.vue'
  const parsed=parse(fs.readFileSync(filename,'utf8'),{filename});assert.deepEqual(parsed.errors,[])
  const script=compileScript(parsed.descriptor,{id:'unified-lab'})
  const template=compileTemplate({source:parsed.descriptor.template.content,filename,id:'unified-lab',compilerOptions:{bindingMetadata:script.bindings}})
  assert.deepEqual(template.errors,[]);report.checks.push('Vue SFC script/template compilation')
  report.passed=true
}catch(error){report.error=String(error.stack);process.exitCode=1}
report.files=['docs/.vitepress/theme/components/UnifiedMultimodalLab.vue','docs/.vitepress/theme/utils/unified-multimodal.mjs','docs/.vitepress/theme/data/unified-multimodal-examples.json','research/reading/multimodal-unified-interactions-spec-v1.md','research/check-unified-interactions-v1.mjs'].map(identity)
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify(report,null,2))
