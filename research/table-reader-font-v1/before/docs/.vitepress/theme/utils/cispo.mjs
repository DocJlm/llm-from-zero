const clean=x=>x===0?0:x
export function cispoWeights(oldPercent=2,currentPercent=5,action=1,advantage=1) {
  if(![oldPercent,currentPercent].every(x=>Number.isInteger(x)&&x>=1&&x<=99))throw new RangeError('probabilities must be integer percentages1..99')
  if(![0,1].includes(action)||![-1,0,1].includes(advantage))throw new RangeError('unknown action or advantage')
  const p=currentPercent/100,oldTaken=action?oldPercent:100-oldPercent,currentTaken=action?currentPercent:100-currentPercent
  const ratio=currentTaken/oldTaken,weight=Math.min(ratio,1.2),score=action-p
  const above=5*currentTaken>6*oldTaken,below=5*currentTaken<4*oldTaken,upperBoundary=5*currentTaken===6*oldTaken,lowerBoundary=5*currentTaken===4*oldTaken
  const dropped=(advantage>0&&above)||(advantage<0&&below)
  const ppo=clean(dropped?0:ratio*advantage*score),cispo=clean(weight*advantage*score)
  const noDetach=advantage===0?0:upperBoundary?null:clean(advantage*score*(above?1.2:ratio*(Math.log(currentTaken/100)+1)))
  return {oldPercent,currentPercent,action,advantage,oldTaken:oldTaken/100,currentTaken:currentTaken/100,ratio,weight,score,ppo,cispo,noDetach,dropped,upperBoundary,noDetachBoundary:upperBoundary&&advantage!==0,ppoBoundary:(advantage>0&&upperBoundary)||(advantage<0&&lowerBoundary)}
}
export function responseWeights(groups=[{positive:2,negative:8}]) {
  if(!Array.isArray(groups)||groups.length<1||groups.length>2)throw new RangeError('one or two question groups required')
  const rows=groups.map(g=>{
    if(!g||![g.positive,g.negative].every(x=>Number.isInteger(x)&&x>=1&&x<=32))throw new RangeError('response lengths must be1..32')
    const total=g.positive+g.negative
    return {...g,total,positiveWeight:g.positive/total,negativeWeight:g.negative/total,tokenMass:clean((g.positive-g.negative)/total),sampleMass:0}
  })
  const total=rows.reduce((s,g)=>s+g.total,0),pooledMass=clean(rows.reduce((s,g)=>s+g.positive-g.negative,0)/total)
  return {groups:rows,tokenMass:clean(rows.reduce((s,g)=>s+g.tokenMass,0)/rows.length),sampleMass:0,pooledMass,total}
}
