// Original scalar illustration. No model, tokenization or network calls.
export const RATIOS=[0.5,0.7,0.8,0.9,1,1.28,1.4,2]
export const METHODS=[['ratio','r × A'],['hard_detach','硬mask · 停止权重求导'],['hard_literal','硬mask · 权重继续求导'],['ppo','PPO · 裁剪目标'],['cispo','CISPO · 权重截断后停止求导']]
export const LOW=.8,HIGH=1.28
export function account(text='0.1',r=1,a=1){
 if(typeof text!=='string'||text.length>24||! /^(?:\d+(?:\.\d*)?|\.\d+)$/.test(text)||!Number.isFinite(Number(text))||Number(text)<.01||Number(text)>.49)
  return {valid:false,error:'请填0.01至0.49的有限小数；空白与其他文字不参与计算。'}
 if(!RATIOS.includes(r)||![1,-1].includes(a))throw new RangeError('unknown fixture')
 const p=Number(text),q=p/r,z=Math.log(p/(1-p)),inside=r>LOW&&r<HIGH,clipped=Math.max(LOW,Math.min(HIGH,r)),logp=Math.log(p),base=r*a*(1-p)
 const values={ratio:[r*a,base],hard_detach:[inside?r*a*logp:0,inside?base:0],hard_literal:[inside?r*a*logp:0,inside?base*(1+logp):0],
  ppo:[Math.min(r*a,clipped*a),(a>0?r<=HIGH:r>=LOW)?base:0],cispo:[clipped*a*logp,clipped*a*(1-p)]}
 const rows=METHODS.map(([id,label])=>({id,label,objective:values[id][0],gradient:values[id][1],after:1/(1+Math.exp(-(z+.01*values[id][1])))}))
 return {valid:true,p,q,r,a,inside,boundary:r===LOW||r===HIGH,rows,maxGradient:Math.max(...rows.map(x=>Math.abs(x.gradient)),1e-12),
  condition:inside?'两种硬mask目标的前向相同；是否停止权重求导，仍会改变梯度。':'严格区间外（包括边界），两种硬mask都为零；PPO与CISPO仍按各自规则计算。'}
}
export function trajectory(retokenized=false,oldest=5,validCount=3){
 if(typeof retokenized!=='boolean'||![5,6,9].includes(oldest)||![0,2,3,4].includes(validCount))throw new RangeError('unknown trace fixture')
 const versions=oldest===9?[9]:[oldest,7,9],age=10-oldest,drop=age>4
 const rewards=Array.from({length:validCount},(_,i)=>i===0?1:0),kept=validCount>2
 const padded=kept?(validCount===3?[...rewards,rewards[0]]:rewards):[]
 const mean=rewards.length?rewards.reduce((s,x)=>s+x,0)/rewards.length:null
 const paddedMean=padded.length?padded.reduce((s,x)=>s+x,0)/padded.length:null
 return {retokenized,oldest,validCount,versions,age,drop,tokens:retokenized?[3,4]:[1,2,4],aligned:!retokenized,
  rewards,padded,kept,mean,paddedMean,uniqueAfter:kept?validCount:0,rowsAfter:padded.length,
  advantages:padded.map(x=>x-paddedMean)}
}
export function decimal(n){return n===null?'无定义':Math.abs(n)<.0000005?'0':n.toFixed(6).replace(/0+$/,'').replace(/\.$/,'')}
export function direction(n){return Math.abs(n)<1e-12?'不变':n>0?'提高概率 ↑':'降低概率 ↓'}
