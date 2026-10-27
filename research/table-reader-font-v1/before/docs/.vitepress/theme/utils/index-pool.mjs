export const INDEX_KEYS = [10, -10, 0, 0, 1, 1, 1, 1]
const softmax = xs => { const m=Math.max(...xs), e=xs.map(x=>Math.exp(x-m)), s=e.reduce((a,b)=>a+b,0); return e.map(x=>x/s) }
export function indexPoolState({visible=8,query=1,weighted=false,leftPad=0}={}) {
  if(!Number.isInteger(visible)||visible<1||visible>8||![1,-1].includes(query)||![0,3].includes(leftPad)||typeof weighted!=='boolean') throw new RangeError('Invalid teaching configuration')
  const groups=[0,1].map(id=>{
    const positions=Array.from({length:4},(_,j)=>4*id+j)
    const weights=weighted&&id===0?[.7,.1,.1,.1]:[.25,.25,.25,.25]
    const complete=positions[3]<visible
    const card=complete?positions.reduce((s,p,j)=>s+INDEX_KEYS[p]*weights[j],0):null
    return {id,positions:positions.map(x=>x+leftPad),complete,weights,card,score:complete?query*card:null}
  })
  const chosen=groups.filter(g=>g.complete).sort((a,b)=>b.score-a.score||a.id-b.id).slice(0,1)
  const tail=Array.from({length:visible%4},(_,i)=>Math.floor(visible/4)*4+i+leftPad)
  const selected=[...chosen.flatMap(g=>g.positions),...tail].sort((a,b)=>a-b)
  const scores=INDEX_KEYS.slice(0,visible).map(k=>k*query), probabilities=softmax(scores)
  const teacher=scores.map((score,id)=>({score,id})).sort((a,b)=>b.score-a.score||a.id-b.id).slice(0,4).map(x=>x.id+leftPad)
  const recall=teacher.filter(x=>selected.includes(x)).length/teacher.length
  const mass=selected.reduce((s,x)=>s+probabilities[x-leftPad],0)
  return {groups,chosen:chosen.map(g=>g.id),selected,tail,teacher,recall,mass,
    tokens:INDEX_KEYS.map((value,i)=>({position:i+leftPad,value,state:i>=visible?'future':tail.includes(i+leftPad)?'tail':selected.includes(i+leftPad)?'chosen':'skipped'}))}
}
