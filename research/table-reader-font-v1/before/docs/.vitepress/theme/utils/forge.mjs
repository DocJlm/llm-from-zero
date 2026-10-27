export function finiteSchedule(durations,window) {
  if(!Array.isArray(durations)||durations.length<1||durations.length>32||durations.some(x=>!Number.isInteger(x)||x<1||x>10000))throw new RangeError('positive integer durations for1..32tasks required')
  if(!Number.isInteger(window)||window<1||window>durations.length)throw new RangeError('invalid window')
  const pending=new Set(durations.map((_,i)=>i)),rows=[];let time=0
  while(pending.size){
    const head=Math.min(...pending),eligible=[...pending].filter(i=>i<head+window)
    let ready=eligible.filter(i=>durations[i]<=time)
    if(!ready.length){time=Math.min(...eligible.map(i=>durations[i]));ready=eligible.filter(i=>durations[i]<=time)}
    const id=ready.toSorted((a,b)=>durations[a]-durations[b]||a-b)[0]
    rows.push({id,virtual_time:time,oldest:head,offset:id-head,eligible,ready,consumed:[...rows.map(r=>r.id)]});pending.delete(id)
  }
  return rows
}
export function windowExample(window=4,slow=9,step=4) {
  if(!Number.isInteger(slow)||slow<2||slow>12||!Number.isInteger(step)||step<1||step>8)throw new RangeError('invalid display settings')
  const durations=Array.from({length:8},(_,i)=>i%2?1:slow),rows=finiteSchedule(durations,window)
  return {durations,rows,selected:rows[step-1],firstFourShort:rows.slice(0,4).filter(x=>x.id%2).length/4,firstBatchTime:rows[3].virtual_time,maxOffset:Math.max(...rows.map(x=>x.offset))}
}
export const prefixPresets=[[2,3,7,11],[1,4,6,8],[3,2,9,5],[2,8,4,13]]
export function prefixExample(preset=0,theta=.5,mode='shared') {
  if(!Number.isInteger(preset)||preset<0||preset>=prefixPresets.length||!Number.isFinite(theta)||theta< -1||theta>2||!['shared','dedup','flat'].includes(mode))throw new RangeError('invalid prefix example')
  const [a,b,c,d]=prefixPresets[preset],paths=[[a,b,5],[a,b,c],[a,b,c,d],[a,13,c]],terms=[]
  paths.forEach((path,sample)=>{for(let t=2;t<path.length;t++)terms.push({sample,prefix:path.slice(0,t),target:path[t],weight:1/(paths.length*(path.length-2))})})
  const mean=p=>p.reduce((s,x)=>s+x,0)/p.length,cache=new Map(terms.map(x=>[x.prefix.join(','),mean(x.prefix)]))
  const sum=(rows,features)=>rows.reduce((r,x)=>{const feature=features(x.prefix),error=theta*feature-x.target;return {loss:r.loss+x.weight*error*error/2,gradient:r.gradient+x.weight*error*feature}}, {loss:0,gradient:0})
  const reference=sum(terms,mean),shared=sum(terms,p=>cache.get(p.join(','))),seen=new Set()
  const annotated=terms.map(x=>{const key=x.prefix.join(',')+'>'+x.target,duplicate=seen.has(key);seen.add(key);return {...x,duplicate}})
  const dedup=sum(annotated.filter(x=>!x.duplicate),p=>cache.get(p.join(',')))
  const polluted=p=>p.length===3&&p[0]===a&&p[1]===b&&p[2]===c?mean([a,b,5,c]):mean(p)
  const flat=sum(terms,polluted),chosen={shared,dedup,flat}[mode]
  return {paths,terms:annotated,reference,shared,dedup,flat,chosen,distinctPrefixes:cache.size,termCount:terms.length,keptTerms:mode==='dedup'?annotated.filter(x=>!x.duplicate).length:terms.length,lossDifference:chosen.loss-reference.loss,gradientDifference:chosen.gradient-reference.gradient}
}
