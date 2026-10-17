// Authored finite teaching calculations. No random sampling, model or network calls.
const finite = (x, name, min, max) => {
  if (typeof x !== 'number' || !Number.isFinite(x)) throw new TypeError(name + ' must be finite')
  if (x < min || x > max) throw new RangeError(name + ' out of range')
  return x
}
const integer = (x, name, min, max) => { finite(x,name,min,max); if (!Number.isInteger(x)) throw new RangeError(name+' must be integer'); return x }
export const clamp = (x, lo, hi) => Math.min(hi,Math.max(lo,x))
export const normalDensity = z => Math.exp(-z*z/2)/Math.sqrt(2*Math.PI)

export function forwardChain({ beta=.36, x0=1, z1=-1, z2=.5 }={}) {
  finite(beta,'beta',.001,.999); for (const [k,v] of Object.entries({x0,z1,z2})) finite(v,k,-10,10)
  const alpha=1-beta, s=Math.sqrt(alpha), n=Math.sqrt(beta)
  const x1=s*x0+n*z1, x2=s*x1+n*z2, variance=1-alpha*alpha
  return { x0,x1,x2,alpha,alpha_bar:alpha*alpha,mean1:s*x0,mean2:alpha*x0,variance1:beta,variance2:variance,
    merged_noise:s*n*z1+n*z2,standardized_noise:(s*n*z1+n*z2)/Math.sqrt(variance),
    covariance:{markov:s*beta,shared:Math.sqrt(beta*variance),independent:0},
    rows:[{time:0,value:x0,signal:x0,noise:0},{time:1,value:x1,signal:s*x0,noise:n*z1},{time:2,value:x2,signal:s*x1,noise:n*z2}] }
}

export function twoPointPosterior(observation=0,prediction=0) {
  finite(observation,'observation',-3,3); finite(prediction,'prediction',-8,8)
  const p=1/(1+Math.exp(-40*observation/9)), meanX=2*p-1
  const epsilon=[(observation+.8)/.6,(observation-.8)/.6], weights=[1-p,p]
  const meanNoise=weights.reduce((s,w,i)=>s+w*epsilon[i],0)
  const minimum=weights.reduce((s,w,i)=>s+w*(epsilon[i]-meanNoise)**2,0)
  const risk=weights.reduce((s,w,i)=>s+w*(epsilon[i]-prediction)**2,0)
  return {observation,p_plus:p,p_minus:1-p,mean_x:meanX,mean_noise:meanNoise,noise_labels:epsilon,
    minimum_MSE:minimum,prediction,MSE:risk,excess_MSE:(prediction-meanNoise)**2}
}

// Adaptive Simpson quadrature. All internal coordinates are standard deviations.
// Integrating only [-10,10] omits less than 1.54e-23 total normal tail mass.
function integral(a,b) {
  if (a>=b) return 0
  const simpson=(l,r,fl,fm,fr)=>(r-l)*(fl+4*fm+fr)/6
  const fa=normalDensity(a),fb=normalDensity(b),fm=normalDensity((a+b)/2), whole=simpson(a,b,fa,fm,fb)
  function refine(l,r,fl,fm,fr,s,eps,depth) {
    const m=(l+r)/2, f1=normalDensity((l+m)/2),f2=normalDensity((m+r)/2)
    const left=simpson(l,m,fl,f1,fm),right=simpson(m,r,fm,f2,fr),delta=left+right-s
    if (Math.abs(delta)<=15*eps) return left+right+delta/15
    if (!depth) throw new Error('quadrature did not converge')
    return refine(l,m,fl,f1,fm,left,eps/2,depth-1)+refine(m,r,fm,f2,fr,right,eps/2,depth-1)
  }
  return refine(a,b,fa,fm,fb,whole,1e-11,20)
}
export function pixelProbability(pixel=128,mean=0,std=1) {
  integer(pixel,'pixel',0,255);finite(mean,'mean',-3,3);finite(std,'std',.05,2)
  const center=2*pixel/255-1, lower=pixel===0?-Infinity:center-1/255,upper=pixel===255?Infinity:center+1/255
  const a=clamp((lower-mean)/std,-10,10),b=clamp((upper-mean)/std,-10,10)
  return {pixel,mean,std,center,lower:Number.isFinite(lower)?lower:'-inf',upper:Number.isFinite(upper)?upper:'+inf',
    probability:integral(a,b),density_at_center:normalDensity((center-mean)/std)/std,
    method:'adaptive Simpson, abs target 1e-11; standard-normal tails beyond 10 sigma omitted',tail_mass_bound:1.54e-23}
}

export function samplingStep({xt=.5,epsilon=.25,eta=0,z=.5,clip='none',at=.36,as=.64}={}) {
  for (const [k,v] of Object.entries({xt,epsilon,z})) finite(v,k,-10,10)
  finite(eta,'eta',0,1);finite(at,'at',.0001,.9999);finite(as,'as',at,1)
  if(as<=at) throw new RangeError('destination must be cleaner')
  if(!['none','keep','recompute'].includes(clip)) throw new RangeError('unknown clip policy')
  const x0=(xt-Math.sqrt(1-at)*epsilon)/Math.sqrt(at),used=clip==='none'?x0:clamp(x0,-1,1)
  const eps=clip==='recompute'?(xt-Math.sqrt(at)*used)/Math.sqrt(1-at):epsilon
  const variance=eta*eta*(1-as)/(1-at)*(1-at/as),direction=Math.sqrt(Math.max(0,1-as-variance))
  const parts=[Math.sqrt(as)*used,direction*eps,Math.sqrt(variance)*z]
  return {x0_prediction:x0,x0_used:used,epsilon_used:eps,sigma_squared:variance,direction,parts,
    mean:parts[0]+parts[1],result:parts.reduce((a,b)=>a+b,0),noise_is_given:true}
}

export function moments(values) {
  if(!Array.isArray(values)||values.length<2||values.length>1000) throw new RangeError('need 2 to 1000 observations')
  values.forEach(x=>finite(x,'observation',-1e6,1e6))
  const mean=values.reduce((a,b)=>a+b,0)/values.length
  const M2=values.reduce((s,x)=>s+(x-mean)**2,0)
  return {count:values.length,mean,M2,variance:M2/(values.length-1)}
}
export function compareDistributions(kind='moments',shift=0) {
  finite(shift,'shift',-3,3)
  if(!['moments','same','collapse'].includes(kind)) throw new RangeError('unknown distribution')
  const reference=[-1,-1,-1,-1,1,1,1,1]
  const generated=(kind==='moments'?[-2,0,0,0,0,0,0,2]:kind==='same'?reference:Array(8).fill(-1)).map(x=>x+shift)
  const r=moments(reference),g=moments(generated)
  const gaussian=(r.mean-g.mean)**2+(Math.sqrt(r.variance)-Math.sqrt(g.variance))**2
  const sorted=[...generated].sort((a,b)=>a-b)
  const empirical=reference.reduce((s,x,i)=>s+(x-sorted[i])**2,0)/8
  return {reference,generated,reference_stats:r,generated_stats:g,gaussian_distance:gaussian,empirical_W2_squared:empirical,
    scope:'one-dimensional given observations, not image FID'}
}

export function resourcePlan({parameters=35746307,globalBatch=128,world=1,microbatch=16,precision='fp32'}={}) {
  integer(parameters,'parameters',1,1e8);integer(globalBatch,'globalBatch',1,1024)
  if(![1,2,4].includes(world)) throw new RangeError('world must be 1,2,4')
  integer(microbatch,'microbatch',1,256)
  if(!['fp32','bf16','fp16'].includes(precision)) throw new RangeError('unknown precision')
  const A=globalBatch/(world*microbatch),valid=Number.isInteger(A)&&A>=1
  const ranks=valid?Array.from({length:world},(_,r)=>Array.from({length:A},(_,a)=>({start:(a*world+r)*microbatch,end:(a*world+r+1)*microbatch}))):[]
  return {parameters,global_batch:globalBatch,world,microbatch,precision,valid,accumulation:valid?A:null,
    states_per_rank_bytes:20*parameters,weights_per_rank_bytes:4*parameters,checkpoint_main_tensor_bytes:16*parameters,
    ideal_ring_send_bytes:2*(world-1)/world*4*parameters,ranks,actual_peak_bytes:null,actual_seconds:null}
}
export function gradientCounterexample(clipped=false) {
  if(typeof clipped!=='boolean') throw new TypeError('clipped must be boolean')
  const gradients=[1,0,5,15,0],correct=gradients.reduce((s,x)=>s+x,0)/5
  const rankMean=(2+7.5)/2, microMean=(.5+5+15+0)/4
  return {gradients,preclip:{correct,rank_mean:rankMean,micro_mean:microMean},clipped,
    displayed:[correct,rankMean,microMean].map(x=>clipped?clamp(x,-1,1):x)}
}
export function teachingRecord(mode,input,result,sources) {
  return JSON.stringify({scope:'authored finite arithmetic / saved observations; not model training or measured hardware performance',mode,input,result,sources},null,2)
}
