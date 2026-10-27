// Original finite teaching calculations. No model, training, network or measured hardware.
const finite=(v,lo,hi)=>{if(typeof v!=='number'||!Number.isFinite(v)||v<lo||v>hi)throw new RangeError('outside finite teaching range');return v}
const integer=(v,lo,hi)=>{finite(v,lo,hi);if(!Number.isInteger(v))throw new RangeError('integer required');return v}
const choice=(v,options)=>{if(!options.includes(v))throw new RangeError('unsupported teaching choice');return v}
const sum=xs=>xs.reduce((a,b)=>a+b,0)
const mse=(a,b)=>sum(a.map((x,i)=>(x-b[i])**2))/a.length
const close=(a,b)=>Math.abs(a-b)<1e-12
const softmax=xs=>{const m=Math.max(...xs),e=xs.map(x=>Math.exp(x-m)),z=sum(e);return e.map(x=>x/z)}

export function representationExample({p=.75,policy='mean',observed='A'}={}) {
  finite(p,0,1);choice(policy,['mean','map','distribution']);choice(observed,['A','B'])
  const originals=[[0,0,2,2],[2,2,0,0]],weights=[p,1-p]
  const mean=originals[0].map((x,i)=>p*x+(1-p)*originals[1][i])
  const chosen=policy==='map'?(p>=.5?0:1):observed==='A'?0:1
  const outputs=policy==='mean'?[{pixels:mean,probability:1}]:policy==='map'?
    [{pixels:originals[chosen],probability:1}]:originals.map((pixels,i)=>({pixels,probability:weights[i]}))
  let risk=0,hit=0
  for(let i=0;i<2;i++)for(const output of outputs){
    risk+=weights[i]*output.probability*mse(originals[i],output.pixels)
    if(originals[i].every((x,k)=>close(x,output.pixels[k])))hit+=weights[i]*output.probability
  }
  return {originals,weights,encoding:[1,1],mean,outputs,displayed:policy==='mean'?mean:originals[chosen],
    displayed_probability:policy==='distribution'?weights[chosen]:1,expected_MSE:risk,original_hit_probability:hit,
    question_success:1,minimum_MSE:4*p*(1-p),MAP_hit:Math.max(p,1-p),
    random_draw_executed:false,criterion:'four-coordinate MSE and exact current-original identity, separately'}
}

export function vocabularyExample({boost=0,target=1,restricted=false}={}) {
  finite(boost,-3,3);choice(target,[0,1,2]);choice(restricted,[true,false])
  const localToJoint=[3,4,2],jointTarget=localToJoint[target],base=[3,1,2,1,3]
  const logits=base.map((x,i)=>Math.log(x)+(i>=2?boost:0)),joint=softmax(logits)
  const image=[0,0,...softmax(logits.slice(2))],active=restricted?image:joint
  const mass=sum(joint.slice(2))
  return {local_to_joint:localToJoint,joint_target:jointTarget,logits,joint,image,active,image_mass:mass,
    target_probability:active[jointTarget],joint_CE:-Math.log(joint[jointTarget]),
    image_CE:-Math.log(image[jointTarget]),type_CE:-Math.log(mass),active_CE:-Math.log(active[jointTarget]),
    gradients:active.map((p,i)=>restricted&&i<2?0:p-(i===jointTarget?1:0)),
    labels:['文字：左','文字：右','局部图码2','局部图码0','局部图码1'],
    gradient_scope:'partial derivatives with respect to independent logits, not guaranteed logit movement after a shared parameter update'}
}

export const sequenceLabels=['BOS','t','BOI','A0','A1','EOI','u','BOI','B0','B1','EOI','v','EOS']
export function attentionExample({rule='block',query=3,future=7}={}) {
  choice(rule,['block','causal','merged']);integer(query,0,12);finite(future,0,10)
  const groups={3:'A',4:'A',8:'B',9:'B'}
  const make=kind=>sequenceLabels.map((_,i)=>sequenceLabels.map((_,j)=>Number(j<=i||
    (kind!=='causal'&&i in groups&&j in groups&&(kind==='merged'||groups[i]===groups[j])))))
  const mask=make(rule),correct=make('block'),input=sequenceLabels.map((_,i)=>i===6?future:0)
  const mix=values=>mask.map(row=>sum(row.map((m,j)=>m*values[j]))/sum(row))
  const first=mix(input),second=mix(first),extra=[]
  mask.forEach((row,i)=>row.forEach((v,j)=>{if(v&&!correct[i][j])extra.push([i,j])}))
  return {labels:sequenceLabels,mask,correct,allowed:sum(mask.map(sum)),extra,query,
    selected_keys:mask[query].flatMap((v,j)=>v?[j]:[]),input,first,second,A0_after_two_layers:second[3],
    future_to_A0_two_layers:mask[3].some((v,k)=>v&&mask[k][6]),
    propagation_scope:'two uniform allowed-position averages with zero logits; not trained attention'}
}

export function samplingExample({prior=2/3,firstMask=.25,secondMask=2/3,tie=true,remask='strict',guidance=2,temperature=1}={}) {
  finite(prior,0,1);finite(firstMask,0,1);finite(secondMask,0,1);choice(tie,[true,false])
  choice(remask,['strict','stable']);finite(guidance,0,5);finite(temperature,.25,2)
  const later=(1-firstMask)*secondMask,masked=firstMask+later
  const posterior=masked===0?null:[prior*later/masked,(1-prior)*later/masked,firstMask/masked]
  const givenA=masked===0||prior===0?null:[later/masked,0,firstMask/masked]
  const confidence=[tie?.2:.1,.2,.8,.9],threshold=[...confidence].sort((a,b)=>a-b)[1]
  const maskedPositions=remask==='strict'?confidence.flatMap((v,i)=>v<threshold?[i]:[]):
    confidence.map((v,i)=>({v,i})).sort((a,b)=>a.v-b.v||a.i-b.i).slice(0,1).map(x=>x.i)
  const candidate=['A','B','A','B'],work=candidate.map((v,i)=>maskedPositions.includes(i)?'M':v)
  return {mask_probability:masked,posterior,given_original_A:givenA,confidence,threshold,
    requested_remask:1,masked_positions:maskedPositions,candidate,next_work:work,
    cfg_logits:[guidance*Math.log(4),0],class_probabilities:softmax([guidance*Math.log(4)/temperature,0]),
    posterior_scope:'absorbing two-step chain; null when the conditioning event has zero probability',
    sampling_scope:'analytic probabilities; no sampled model tokens; class temperature separate from remask ordering'}
}

export function reductionExample({theta=.5,firstCount=1,method='naive',taskP=.75}={}) {
  finite(theta,-1,1);integer(firstCount,1,3);choice(method,['global','naive','rank','micro']);finite(taskP,0,1)
  const targets=[2,-1,-1,-1],gradients=targets.map(y=>2*(theta-y)),counts=[firstCount,4-firstCount]
  const local=[sum(gradients.slice(0,firstCount))/counts[0],sum(gradients.slice(firstCount))/counts[1]]
  const weights=gradients.map((_,i)=>method==='naive'?1/(2*counts[i<firstCount?0:1]):1/4)
  const actual=sum(weights.map((w,i)=>w*gradients[i])),global=sum(gradients)/4
  const taskWeights=taskP===0||taskP===1?null:[.5/taskP,.5/(1-taskP)]
  return {targets,gradients,counts,local_gradients:local,per_sample_weights:weights,
    global_gradient:global,active_gradient:actual,absolute_error:Math.abs(actual-global),
    rank_loss_coefficients:counts.map(n=>2*n/4),micro_loss_coefficients:counts.map(n=>n/4),
    task_loss_coefficients:taskWeights,task_effective_weights:taskWeights?.map((w,i)=>w*(i===0?taskP:1-taskP))??null,
    actual_DDP_run:false,actual_optimizer_call:false}
}

export function evaluationExample({returned=88,parsed=80,correct=64,colorA='blue',answerA='blue',colorB='blue',answerB='red',promptPositions=40,branches=2,replicas=1}={}) {
  integer(returned,0,96);integer(parsed,0,returned);integer(correct,0,parsed)
  for(const color of [colorA,answerA,colorB,answerB])choice(color,['red','blue'])
  integer(promptPositions,8,128);choice(branches,[1,2]);integer(replicas,1,4)
  const rows=[{slot:'A',requested:'red',actual:colorA,answer:answerA},{slot:'B',requested:'blue',actual:colorB,answer:answerB}]
    .map(row=>({...row,G:row.requested===row.actual,Q:row.answer===row.actual,joint:row.requested===row.actual&&row.answer===row.actual}))
  const g=sum(rows.map(row=>Number(row.G)))/2,q=sum(rows.map(row=>Number(row.Q)))/2
  const per=24*2*16*128*2*branches,positions=promptPositions+576,bytes=per*positions
  return {expected:96,returned,parsed,correct,missing:96-returned,unparseable:returned-parsed,wrong:parsed-correct,
    return_coverage:returned/96,parseable_coverage:parsed/96,accuracy_all:correct/96,accuracy_parseable:parsed?correct/parsed:null,
    rows,G:g,Q:q,joint:sum(rows.map(row=>Number(row.joint)))/2,product_of_marginals:g*q,
    nominal_KV_per_position_bytes:per,assumed_cached_positions:positions,nominal_KV_single_device_bytes:bytes,
    nominal_KV_single_device_MiB:bytes/2**20,nominal_KV_all_replicas_MiB:bytes*replicas/2**20,
    measured_memory:false,cache_assumption:'all declared positions already forwarded; not a claim about final real autoregressive cache length',
    counts_scope:'user-controlled hypothetical observations, not Lab113 model results'}
}

export function teachingRecord(mode,input,result,sources) {
  return JSON.stringify({schema:'lab113-unified-teaching-v1',mode,input,result,sources,
    scope:'original deterministic calculations and hypothetical counts; no model, optimizer or GPU execution'},null,2)
}
