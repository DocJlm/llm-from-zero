// Original scalar arithmetic for the teaching UI; no model or autograd runtime.
export const MODES=['baseline','egs','input-lr']
export function gradients(c,alpha,mode='egs',shared=false){
  if(!Number.isFinite(alpha)||alpha<0||alpha>1)throw new RangeError('alpha must be between zero and one')
  if(!['baseline','egs','forward_scale'].includes(mode))throw new RangeError('unknown gradient mode')
  const e=c.embedding,w=shared?e:c.projection,t=c.target
  const h=mode==='forward_scale'?alpha*e:e
  const derivative=mode==='baseline'?1:alpha
  const output=w*h,error=output-t
  const inputPath=error*w*derivative,outputPath=error*h
  return {output,loss:error*error/2,embedding:inputPath+(shared?outputPath:0),projection:shared?null:outputPath,inputPath,outputPath}
}
export function clipPair(g,limit){
  const norm=Math.hypot(...g),coefficient=Math.min(1,limit/(norm+1e-6))
  return {norm,coefficient,after:g.map(x=>x*coefficient)}
}
function advance(values,g,optimizer,rates,state,epsilon,decay=0){
  if(optimizer==='SGD')return {values:values.map((p,i)=>p-rates[i]*g[i]),state:null}
  const step=(state?.step??0)+1
  const m=g.map((x,i)=>.9*(state?.m[i]??0)+.1*x)
  const v=g.map((x,i)=>.95*(state?.v[i]??0)+.05*x*x)
  const next=values.map((p,i)=>p*(1-rates[i]*decay)-rates[i]*(m[i]/(1-.9**step))/(Math.sqrt(v[i]/(1-.95**step))+epsilon))
  return {values:next,state:{step,m,v}}
}
export function updateComparison(c,{alpha=c.alpha,optimizer='AdamW',history=false,clip=false}={}){
  if(!['SGD','AdamW'].includes(optimizer))throw new RangeError('unknown optimizer')
  if(history&&optimizer!=='AdamW')throw new RangeError('shared history is defined for AdamW')
  gradients(c,alpha)
  let before=[c.embedding,c.projection],state=null
  if(history){
    const p=gradients(c,1,'baseline'),first=advance(before,[p.embedding,p.projection],optimizer,[c.learning_rate,c.learning_rate],state,c.adam_epsilon)
    before=first.values;state=first.state
  }
  const current={...c,embedding:before[0],projection:before[1]}
  const rows=MODES.map(mode=>{
    const p=gradients(current,alpha,mode==='egs'?'egs':'baseline'),raw=[p.embedding,p.projection]
    const clipping=clipPair(raw,c.clip_norm),used=clip?clipping.after:raw
    const rates=[c.learning_rate*(mode==='input-lr'?alpha:1),c.learning_rate]
    const next=advance(before,used,optimizer,rates,state,c.adam_epsilon)
    return {mode,output:p.output,loss:p.loss,raw,used,coefficient:clip?clipping.coefficient:1,rates,after:next.values,delta:before.map((x,i)=>x-next.values[i])}
  })
  return {before,history,optimizer,clip,rows}
}
export function zeroGradientDecay(c){
  const p=gradients(c,0,'egs'),before=[c.embedding,c.projection]
  const next=advance(before,[p.embedding,p.projection],'AdamW',[c.learning_rate,c.learning_rate],null,c.adam_epsilon,c.weight_decay)
  return before.map((x,i)=>x-next.values[i])
}
export function formatScalar(value){
  if(value===null)return '—'
  if(Object.is(value,-0)||Math.abs(value)<1e-14)return '0'
  return Number(value.toPrecision(7)).toString()
}
