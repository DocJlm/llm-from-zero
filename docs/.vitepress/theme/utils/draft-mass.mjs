// Counts are in twelfths. Only display fractions are reduced.
const gcd=(a,b)=>b===0?a:gcd(b,a%b)
const fmt=(n,d=12)=>{
  const g=gcd(n,d)
  return d===g?String(n/g):(n/g)+'/'+(d/g)
}
export const scenarios=Object.freeze(['原例','两者相同','只提 D'])
export const tokens=Object.freeze(['A','B','C','D'])

export function draftMass(example,wrong,focus) {
  if (![0,1,2].includes(example) || typeof wrong!=='boolean' || ![0,1,2,3].includes(focus))
    throw new RangeError('请选择已给出的分布与词符')
  const p=[6,4,2,0]
  const q=[[3,6,0,3],p,[0,0,0,12]][example]
  const keep=p.map((x,i)=>Math.min(x,q[i]))
  const give=q.map((x,i)=>x-keep[i])
  const missing=p.map((x,i)=>x-keep[i])
  const z=give.reduce((s,x)=>s+x,0)
  // No rejection means no conditional redraw. Avoid evaluating an undefined 0/0.
  const denom=wrong?12:z
  const draw=wrong?p:missing
  const total=keep.map((n,i)=>z?fmt(n*denom+z*draw[i],12*denom):fmt(n))
  return {
    rows:tokens.map((name,i)=>[name,fmt(q[i]),fmt(p[i]),total[i]]),
    accepted:fmt(12-z), rejected:fmt(z), kept:fmt(keep[focus]),
    conditional:z?fmt(draw[focus],denom):null,
    from:give.map(n=>z?fmt(n*draw[focus],12*denom):'0'),
    matches:total.every((v,i)=>v===fmt(p[i]))
  }
}
