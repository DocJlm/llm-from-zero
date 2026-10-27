// Original teaching models. No author benchmark or neural run is simulated as measured data.
const oneOf=(x,values,name)=>{if(!values.includes(x))throw new RangeError(name)}
export const ERROR_PROBS=[.05,.1,.2],GOOD_PROBS=[.8,.9,.95],SHARED_PROBS=[0,.25,.5,1]
export function judgeAgreement({p=.1,q=.9,k=4,shared=0,rule='all'}={}){
 oneOf(p,ERROR_PROBS,'p');oneOf(q,GOOD_PROBS,'q');oneOf(shared,SHARED_PROBS,'shared');oneOf(rule,['all','majority'],'rule');if(!Number.isInteger(k)||k<1||k>6)throw new RangeError('k')
 const threshold=rule==='all'?k:Math.floor(k/2)+1
 const tail=x=>{let sum=0;for(let successes=threshold;successes<=k;successes++){let choose=1;for(let j=1;j<=successes;j++)choose=choose*(k-j+1)/j;sum+=choose*x**successes*(1-x)**(k-successes)}return sum}
 const independentWrong=tail(p),independentGood=tail(q)
 const falseAccept=shared*p+(1-shared)*independentWrong,goodAccept=shared*q+(1-shared)*independentGood
 return {threshold,falseAccept,goodAccept,falseReject:1-goodAccept,independentWrong,independentGood,expectedWrongPer10000:falseAccept*10000,expectedRejectedGoodPer10000:(1-goodAccept)*10000,calls:k}
}
export function percent(value){if(!Number.isFinite(value)||value<0||value>1+1e-12)throw new RangeError('probability');if(value===0)return '0%';return value<.000001?(value*100).toExponential(3)+'%':(value*100).toFixed(4).replace(/\.?0+$/,'')+'%'}
export const BRACKETS=['ABCD','ACBD','ADBC']
export function proofSelection({pool='all',aggregate='min',selector='style',repair='none',bracket='ADBC'}={}){
 oneOf(pool,['all','bc','ad'],'pool');oneOf(aggregate,['endpoint','mean','min'],'aggregate');oneOf(selector,['score','style','bracket'],'selector');oneOf(repair,['none','coefficient','goal'],'repair');oneOf(bracket,BRACKETS,'bracket')
 const repaired=repair==='coefficient',constant=2*3,linear=2+3
 const original=[
  {id:'A',title:'分步展开',lines:['n×n = n²','2n + 3n = 5n','2×3 = 6','所以得到 n² + 5n + 6'],scores:[1,1,.75],length:120,valid:constant===6&&linear===5,key:'stepwise',reason:'每一步与原题一致，结论覆盖所有整数。'},
  {id:'B',title:'长文叙述',lines:['先分组，再逐项展开。','中间一步：2×3 = '+(repaired?6:7),'末行：n² + 5n + 6'],scores:[1,repaired?1:.25,1],length:420,valid:constant===(repaired?6:7),key:repaired?'stepwise':'wrong-middle',reason:repaired?'只把错误乘法改成6；它与A仍是同一种证明结构。':'2×3是6；末行写对，不能修复中间写7的错误。'},
  {id:'C',title:'代入一个点',lines:['只取 n = 0。','左边 = 2×3 = 6','右边 = 6，所以成立。'],scores:[1,0,1],length:200,valid:false,key:'one-point',reason:'只核n=0，没有证明原题对所有整数成立。'},
  {id:'D',title:'直接展开',lines:['按精确乘法规则展开：','(n+2)(n+3) = n² + 5n + 6'],scores:[1,1,.5],length:80,valid:constant===6&&linear===5,key:'direct-expansion',reason:'使用明确允许的精确展开规则；不据此推断与A统计独立。'}
 ]
 const allowed=pool==='all'?'ABCD':pool==='bc'?'BC':'AD'
 const candidates=original.filter(c=>allowed.includes(c.id)).map(c=>({...c,score:aggregate==='endpoint'?c.scores[0]:aggregate==='mean'?c.scores.reduce((a,b)=>a+b,0)/3:Math.min(...c.scores)}))
 const byId=new Map(candidates.map(c=>[c.id,c])),matches=[]
 const higher=(a,b,field)=>b[field]-a[field]||a.id.localeCompare(b.id,'en')
 let selected
 if(selector==='score')selected=[...candidates].sort((a,b)=>higher(a,b,'score'))[0]
 else if(selector==='style')selected=[...candidates].sort((a,b)=>higher(a,b,'length'))[0]
 else {
  const winner=(a,b)=>{if(a.id==='C')return b;if(b.id==='C')return a;const wins=new Set(['AB','BD','DA']);return wins.has(a.id+b.id)?a:b}
  let round=[...bracket].filter(id=>byId.has(id)).map(id=>byId.get(id))
  while(round.length>1){const next=[];for(let i=0;i<round.length;i+=2){if(!round[i+1]){next.push(round[i]);continue}const a=round[i],b=round[i+1],win=winner(a,b);matches.push({left:a.id,right:b.id,winner:win.id});next.push(win)}round=next}
  selected=round[0]
 }
 const valid=candidates.filter(c=>c.valid),poolHasValid=valid.length>0
 return {candidates,selected:selected.id,selectedValid:selected.valid,poolHasValid,validCount:valid.length,distinctValidStructures:new Set(valid.map(c=>c.key)).size,selectionLoss:poolHasValid&&!selected.valid?1:0,matches,repairAccepted:repair==='coefficient',repairRejected:repair==='goal',statement:'对所有整数n，(n+2)(n+3)=n²+5n+6。',scope:'Original finite teaching certificates and fixed judge/ranker rules; not model outputs'}
}
