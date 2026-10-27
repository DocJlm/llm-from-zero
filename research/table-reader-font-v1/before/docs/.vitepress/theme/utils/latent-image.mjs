// Original finite teaching examples. No model, randomness, network, or measured costs.
const number = (x, name, min, max) => {
  if (typeof x !== 'number' || !Number.isFinite(x)) throw new TypeError(`${name} must be finite`)
  if (x < min || x > max) throw new RangeError(`${name} out of range`)
  return x
}
const integer = (x, name, min, max) => {
  number(x, name, min, max)
  if (!Number.isInteger(x)) throw new RangeError(`${name} must be integer`)
  return x
}

export function representationSize({ side=512, factor=8, channels=4, pixelBytes=1, latentBytes=4 }={}) {
  integer(side,'side',16,4096);integer(factor,'factor',1,64);integer(channels,'channels',1,128)
  if (side % factor) throw new RangeError('side must be divisible by factor')
  for (const x of [pixelBytes,latentBytes]) if (![1,2,4,8].includes(x)) throw new RangeError('unsupported bytes')
  const latentSide=side/factor, pixelPositions=side**2, latentPositions=latentSide**2
  const pixelScalars=pixelPositions*3,latentScalars=latentPositions*channels
  const pixelStorage=pixelScalars*pixelBytes,latentStorage=latentScalars*latentBytes
  return { pixel_shape:[side,side,3],latent_shape:[latentSide,latentSide,channels],
    pixel_positions:pixelPositions,latent_positions:latentPositions,pixel_scalars:pixelScalars,latent_scalars:latentScalars,
    pixel_bytes:pixelStorage,latent_bytes:latentStorage,position_ratio:pixelPositions/latentPositions,
    scalar_ratio:pixelScalars/latentScalars,byte_ratio:pixelStorage/latentStorage,measured_speedup:null }
}

export function collision({ probability=.5, prediction=0 }={}) {
  number(probability,'probability',0,1);number(prediction,'prediction',-1,1)
  const mean=2*probability-1,minimum=4*probability*(1-probability)
  const risk=probability*(prediction-1)**2+(1-probability)*(prediction+1)**2
  return { probability_A:probability,probability_B:1-probability,codes:[0,0],prediction:[prediction,-prediction],
    optimal_prediction:[mean,-mean],deterministic_risk:risk,minimum_risk:minimum,excess_risk:(prediction-mean)**2,
    independent_correct_sampler_risk:8*probability*(1-probability),legal_prediction:Math.abs(prediction)===1 }
}

export function latentScale({ scale=1, alphaBar=.64 }={}) {
  number(scale,'scale',.1,8);number(alphaBar,'alphaBar',.01,.99)
  const signalVariance=alphaBar*scale**2,noiseVariance=1-alphaBar
  // Population U: mean=1, variance=1. Separately given path u=2, epsilon=1.
  const a=Math.sqrt(alphaBar),b=Math.sqrt(noiseVariance),clean=2*scale,noisy=a*clean+b
  const predictedClean=(noisy-b)/a
  return { raw_mean:1,raw_variance:1,scaled_mean:scale,scaled_variance:scale**2,
    noisy_mean:a*scale,signal_variance:signalVariance,noise_variance:noiseVariance,
    variance_SNR:signalVariance/noiseVariance,second_moment_SNR:2*signalVariance/noiseVariance,
    given_u:2,given_noise:1,given_noisy_value:noisy,recovered_z:predictedClean,recovered_u:predictedClean/scale,
    wrong_unscaled_decoder_input:predictedClean }
}

export function crossAttention({ focus=1, mask='all', permute=false }={}) {
  number(focus,'focus',.25,4)
  if (!['all','first-two','first','none'].includes(mask)) throw new RangeError('invalid mask')
  if (typeof permute!=='boolean') throw new TypeError('permute must be boolean')
  const order=permute?[2,0,1]:[0,1,2],keys=[[1,0],[0,1],[0,0]],values=[[1,0],[0,1],[-1,1]]
  const validIds=mask==='all'?[0,1,2]:mask==='first-two'?[0,1]:mask==='first'?[0]:[]
  const queries=[[Math.sqrt(2)*Math.log(2)*focus,0],[0,Math.sqrt(2)*Math.log(2)*focus]]
  const logits=queries.map(q=>order.map(i=>q.reduce((s,x,j)=>s+x*keys[i][j],0)/Math.sqrt(2)))
  const valid=validIds.length>0
  const weights=valid?logits.map(row=>{
    const max=Math.max(...row.filter((_,j)=>validIds.includes(order[j])))
    const exp=row.map((x,j)=>validIds.includes(order[j])?Math.exp(x-max):0),sum=exp.reduce((a,b)=>a+b,0)
    return exp.map(x=>x/sum)
  }):null
  const output=valid?weights.map(row=>[0,1].map(j=>row.reduce((s,w,i)=>s+w*values[order[i]][j],0))):null
  return { valid,reason:valid?null:'No readable condition: attention is undefined; do not invent uniform weights',
    queries,order,keys:order.map(i=>keys[i]),values:order.map(i=>values[i]),readable:order.map(i=>validIds.includes(i)),
    logits,weights,output,query_key_width:2 }
}

export function guidanceMix(scale=4) {
  number(scale,'scale',0,5)
  const conditional=[.2,-.4],unconditional=[.8,.1]
  return { conditional,unconditional,scale_s:scale,scale_w:scale-1,
    difference:conditional.map((c,i)=>c-unconditional[i]),
    mixed:conditional.map((c,i)=>unconditional[i]+scale*(c-unconditional[i])),
    quality:null,diversity:null }
}

export function twoStageCost({ route='AE', images=24, steps=20, guidance=3, batch=6, world=4, micro=3, parameters }={}) {
  if (!['PIX','AE','KL','VQ'].includes(route)) throw new RangeError('invalid route')
  integer(images,'images',1,50000);integer(steps,'steps',1,1000);integer(batch,'batch',1,128)
  integer(world,'world',1,8);integer(micro,'micro',1,64);number(guidance,'guidance',0,5)
  if (!parameters) throw new TypeError('bound parameter counts required')
  const first=route==='PIX'?0:parameters[route],denoiser=parameters[route==='PIX'?'PIX-denoiser':'LAT-denoiser']
  integer(first,'first',0,1e9);integer(denoiser,'denoiser',1,1e9)
  const accumulation=24/(world*micro),valid=Number.isInteger(accumulation)&&accumulation>=1
  const branches=guidance===1?1:2,batches=Math.ceil(images/batch),tail=images%batch||batch
  return { route,first_stage_parameters:first,denoiser_parameters:denoiser,
    first_stage_planned_updates:route==='PIX'?0:3000,denoiser_planned_updates:6000,
    global_batch:24,world,microbatch:micro,valid_accumulation:valid,accumulation:valid?accumulation:null,
    rank_sum_coefficient:valid?world/24:null,images,steps,guidance,branches_per_step:branches,
    batches,last_batch_images:tail,branch_sample_evaluations:images*steps*branches,batch_network_calls:batches*steps,
    per_image_decodes:route==='PIX'?0:images,
    per_rank_denoiser_state_bytes:20*denoiser,per_rank_frozen_first_bytes:4*first,
    per_rank_specified_state_bytes:20*denoiser+4*first,
    measured_wall_seconds:null,measured_peak_memory_bytes:null,measured_quality:null }
}

export const teachingRecord = (mode,input,result,sources) => JSON.stringify({
  kind:'deterministic_teaching_calculation',version:1,mode,input,result,
  scope:'Authored finite examples and declared parameter shapes. No training, model sampling, quality or hardware measurement.',sources
},null,2)
