// Original scalar-policy illustration. Inputs match Lab129; no model or service is called.
import example from '../data/glm45-reward-case.json' with {type:'json'}
export const CASES=example.cases
export const LABELS={length_conflict:'短成功、长失败',equal_length:'两份一样长',all_zero:'两份都失败',all_one:'两份都成功',rewards_swapped:'交换成功与失败',environment_padding:'插入三个环境占位步'}
export function rewardAccount(id,thetaText='0',includeEnvironment=false){
  const row=CASES.find(x=>x.id===id)
  if(!row)throw new RangeError('unknown teaching case')
  if(typeof thetaText!=='string'||! /^-?(?:\d+(?:\.\d*)?|\.\d+)$/.test(thetaText)||thetaText.length>32||!Number.isFinite(Number(thetaText))||Math.abs(Number(thetaText))>8)
    return {valid:false,error:'请输入−8至8之间的有限小数；空白或其他文字不参与计算。'}
  if(typeof includeEnvironment!=='boolean')throw new TypeError('mask condition must be boolean')
  const theta=Number(thetaText),traces=row.trajectories,K=traces.length
  const rewardMean=traces.reduce((s,t)=>s+t.reward,0)/K
  const counts=traces.map(t=>t.steps.filter(s=>includeEnvironment||s.role==='generated').length)
  const total=counts.reduce((a,b)=>a+b,0)
  const rows=traces.map((trace,i)=>{
    const selected=trace.steps.filter(s=>includeEnvironment||s.role==='generated')
    const advantage=trace.reward-rewardMean
    const logSum=selected.reduce((sum,s)=>{const z=theta*s.feature;return sum+s.action*z-Math.max(z,0)-Math.log1p(Math.exp(-Math.abs(z)))},0)
    const derivativeSum=selected.reduce((sum,s)=>sum+s.feature*(s.action-1/(1+Math.exp(-theta*s.feature))),0)
    return {index:i+1,reward:trace.reward,advantage,length:selected.length,generated:trace.steps.filter(s=>s.role==='generated').length,
      logMean:logSum/selected.length,derivativeMean:derivativeSum/selected.length,
      sequenceObjective:advantage*logSum/selected.length/K,tokenObjective:advantage*logSum/total,
      sequenceGradient:advantage*derivativeSum/selected.length/K,tokenGradient:advantage*derivativeSum/total}
  })
  const sum=key=>rows.reduce((s,r)=>s+r[key],0)
  return {valid:true,id,theta,includeEnvironment,rewardMean,total,rows,
    environmentCount:traces.reduce((s,t)=>s+t.steps.filter(x=>x.role==='environment').length,0),
    centeredMean:rows.reduce((s,r)=>s+r.advantage,0)/K,
    sequenceObjective:sum('sequenceObjective'),tokenObjective:sum('tokenObjective'),
    sequenceGradient:sum('sequenceGradient'),tokenGradient:sum('tokenGradient'),
    sequenceAfter:theta+.1*sum('sequenceGradient'),tokenAfter:theta+.1*sum('tokenGradient')}
}
export function decimal(n){return Math.abs(n)<.0000005?'0':n.toFixed(6).replace(/0+$/,'').replace(/\.$/,'')}
export function direction(n){return Math.abs(n)<1e-12?'保持不变':n>0?'增大参数 ↑':'减小参数 ↓'}
