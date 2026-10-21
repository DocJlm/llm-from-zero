// Original symbolic construction. No tokenization or learned model is executed.
export const MASK='<mask>',SOP='<sop>',EOP='<eop>'
export const tokenName=t=>t===MASK?'空':t===SOP?'开始':t===EOP?'结束':t
export function buildLayout(example,order=example.generation_order){
  const {tokens,spans}=example
  if(!Array.isArray(tokens)||tokens.length<1||tokens.length>24||tokens.some(t=>typeof t!=='string'||!t||[MASK,SOP,EOP].includes(t)))throw new RangeError('invalid token symbols')
  if(!Array.isArray(spans)||spans.length<1||spans.length>4)throw new RangeError('invalid spans')
  let previous=0
  for(const span of spans){
    if(!Array.isArray(span)||span.length!==2||span.some(n=>!Number.isSafeInteger(n))||!(previous<=span[0]&&span[0]<span[1]&&span[1]<=tokens.length))throw new RangeError('spans must be sorted, nonempty and disjoint')
    previous=span[1]
  }
  if(!Array.isArray(order)||order.length!==spans.length||order.some(n=>!Number.isSafeInteger(n))||[...order].sort((a,b)=>a-b).some((n,i)=>n!==i))throw new RangeError('invalid span permutation')
  const source=[],anchors=[];let last=0
  spans.forEach(([start,end])=>{source.push(...tokens.slice(last,start));anchors.push(source.length);source.push(MASK);last=end})
  source.push(...tokens.slice(last))
  const inputs=[...source],targets=[...source],position1=source.map((_,i)=>i),position2=source.map(()=>0)
  for(const i of order){const span=tokens.slice(...spans[i]);inputs.push(SOP,...span);targets.push(...span,EOP);position1.push(...Array(span.length+1).fill(anchors[i]));position2.push(...Array.from({length:span.length+1},(_,j)=>j+1))}
  const a=source.length,n=inputs.length
  const mask=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>j<a||j<=i))
  const lossMask=inputs.map((_,i)=>Number(i>=a))
  return {source,inputs,targets,position1,position2,lossMask,sourceLength:a,targetCount:n-a,inputLength:n,mask,edges:mask.flat().filter(Boolean).length,order:[...order]}
}
export function attentionMask(layout,wrongPrefix=false){
  return layout.mask.map((row,i)=>wrongPrefix&&i<layout.sourceLength?row.map(()=>true):[...row])
}
export function visibleKeys(mask,query){
  if(!Number.isSafeInteger(query)||query<0||query>=mask.length)throw new RangeError('invalid query')
  return mask[query].flatMap((allow,j)=>allow?[j]:[])
}
export function influencePath(mask,query,key,maxLayers){
  visibleKeys(mask,query);visibleKeys(mask,key)
  if(!Number.isSafeInteger(maxLayers)||maxLayers<0||maxLayers>2)throw new RangeError('only zero to two layers are supported')
  let queue=[[query]],seen=new Set([query])
  while(queue.length){const path=queue.shift(),node=path.at(-1);if(node===key)return [...path].reverse();if(path.length-1===maxLayers)continue
    for(const next of visibleKeys(mask,node))if(!seen.has(next)){seen.add(next);queue.push([...path,next])}}
  return null
}
const gcd=(a,b)=>{while(b){[a,b]=[b,a%b]}return a<0n?-a:a}
function rational(n,d=1n){const g=gcd(n,d);return {n:n/g,d:d/g}}
function add(a,b){return rational(a.n*b.d+b.n*a.d,a.d*b.d)}
function average(mask,values){return mask.map(row=>{const selected=values.filter((_,i)=>row[i]);if(!selected.length)throw new RangeError('empty visible row');const sum=selected.reduce(add,rational(0n));return rational(sum.n,sum.d*BigInt(selected.length))})}
function view(value){return {text:value.d===1n?String(value.n):`${value.n}/${value.d}`,decimal:Number(value.n)/Number(value.d)}}
export function flowExperiment(layout,wrongPrefix=false,layers=2){
  if(![1,2].includes(layers))throw new RangeError('choose one or two layers')
  const query=layout.sourceLength,future=query+1,mask=attentionMask(layout,wrongPrefix)
  const input=layout.inputs.map((_,i)=>rational(i===future?1n:0n)),one=average(mask,input),two=average(mask,one)
  return {query,future,mask,layers,wrongPrefix,edges:mask.flat().filter(Boolean).length,
    input:input.map(view),one:one.map(view),two:two.map(view),value:view((layers===1?one:two)[query]),
    path:influencePath(mask,query,future,layers),directVisible:visibleKeys(mask,query)}
}
