function cost(p,q,kind) {
  const ce = -p*Math.log(q) - (1-p)*Math.log1p(-q)
  return kind === 'CE' ? ce : ce + p*Math.log(p) + (1-p)*Math.log1p(-p)
}

export function prefixGradient(percent,kind) {
  if (!Number.isInteger(percent) || percent<=0 || percent>=100 || !['CE','KL'].includes(kind)) {
    throw new RangeError('请选取 1% 到 99% 的概率以及 KL 或 CE')
  }
  const q=percent/100, A=cost(.55,.8,kind), B=cost(.05,.1,kind)
  const loss=(cost(.6,q,kind)+q*A+(1-q)*B)/2
  const fixed=(q-.6)/2, extra=(A-B)*q*(1-q)/2
  return {A,B,loss,fixed,extra,full:fixed+extra}
}
export const describeStep = gradient => Math.abs(gradient)<1e-12 ? '不变' : gradient>0 ? '调低' : '调高'
