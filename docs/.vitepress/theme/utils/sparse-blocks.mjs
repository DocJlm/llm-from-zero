// Original pedagogical arithmetic; no model/kernel invocation.
export const GROUP_SCORES = Object.freeze([
  Object.freeze([9,1,7,0,2,8,1,0,6,1,4,99]),
  Object.freeze([1,0,0,8,3,1,2,0,7,6,5,99])
])
const integer=(x,min,max)=>Number.isInteger(x)&&x>=min&&x<=max
const percent=x=>{if(!integer(x,1,99))throw new RangeError('percentage must be an integer from1to99');return x/100}
export function blockSelection({blockSize=2,topk=2,query=9,group=0,allowFuture=false}={}){
  if(![2,3,4].includes(blockSize)||!integer(topk,1,3)||!integer(query,0,11)||!integer(group,0,1)||typeof allowFuture!=='boolean')throw new RangeError('invalid selection geometry')
  const scores=GROUP_SCORES[group],current=Math.floor(query/blockSize)
  const rows=Array.from({length:Math.ceil(scores.length/blockSize)},(_,id)=>{
    const tokens=scores.slice(id*blockSize,(id+1)*blockSize).map((score,j)=>({index:id*blockSize+j,score,visible:id*blockSize+j<=query}))
    const visible=tokens.filter(t=>t.visible)
    return {id,tokens,score:visible.length?Math.max(...visible.map(t=>t.score)):null,rawScore:Math.max(...tokens.map(t=>t.score)),current:id===current}
  })
  const choose=wrong=>{
    const candidates=rows.filter(r=>r.id!==current&&(wrong||r.score!==null))
    candidates.sort((a,b)=>(wrong?b.rawScore-a.rawScore:b.score-a.score)||a.id-b.id)
    return [current,...candidates.slice(0,topk-1).map(r=>r.id)].sort((a,b)=>a-b)
  }
  const selected=choose(allowFuture),correctSelected=choose(false)
  const blocks=rows.map(r=>({...r,selected:selected.includes(r.id),future:r.id>current}))
  return {blocks,current,selected,correctSelected,visibleTokens:blocks.filter(b=>b.selected).flatMap(b=>b.tokens).filter(t=>t.visible).length,futureSlots:blocks.filter(b=>b.selected&&b.future).length}
}
export function meanTeacher(a,b){
  a=percent(a);b=percent(b)
  const rootA=Math.sqrt(a*b),rootB=Math.sqrt((1-a)*(1-b))
  return {correct:(a+b)/2,wrong:rootA/(rootA+rootB)}
}
export function conditionalTeacher(massA,massB){
  const a=percent(massA),b=percent(massB),p=8/9,q=1/3
  return {correct:(p+q)/2,wrong:(a*p+b*q)/(a+b),heads:[[a*p,a*(1-p),1-a],[b*q,b*(1-q),1-b]]}
}
export function mergePartials(ratio){
  if(!integer(ratio,1,20))throw new RangeError('ratio must be an integer from1to20')
  const lseA=0,lseB=Math.log(ratio),globalLse=Math.log1p(ratio)
  return {correct:10*Math.exp(lseB-globalLse),wrong:5,weights:[Math.exp(lseA-globalLse),Math.exp(lseB-globalLse)],globalLse}
}
