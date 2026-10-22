export function spectral2(a) {
  const [[x,y],[z,w]]=a,p=x*x+z*z,q=y*y+w*w,r=x*y+z*w
  return Math.sqrt((p+q+Math.sqrt((p-q)**2+4*r*r))/2)
}
const multiply=(a,x)=>a.map(row=>row.reduce((s,v,j)=>s+v*x[j],0))
export function mixingStats(a,x,depth=1) {
  let output=[...x];for(let i=0;i<depth;i++)output=multiply(a,output)
  const rowSums=a.map(row=>row.reduce((s,x)=>s+x,0)),colSums=[a[0][0]+a[1][0],a[0][1]+a[1][1]]
  return {matrix:a,input:x,output,rowSums,colSums,
    rowError:Math.max(...rowSums.map(x=>Math.abs(x-1))),columnError:Math.max(...colSums.map(x=>Math.abs(x-1))),
    meanIn:(x[0]+x[1])/2,meanOut:(output[0]+output[1])/2,
    energyIn:x[0]**2+x[1]**2,energyOut:output[0]**2+output[1]**2,norm:spectral2(a)}
}
export function idealMix(p=.5,depth=1,x=[1,-1]) {
  if(!Number.isFinite(p)||p<0||p>1||!Number.isInteger(depth)||depth<1||depth>8||x.length!==2||!x.every(Number.isFinite))throw new RangeError('Invalid ideal mixing inputs')
  return mixingStats([[p,1-p],[1-p,p]],x,depth)
}
const normalize=(a,axis,epsilon)=>{
  const sums=axis==='row'?a.map(row=>row.reduce((s,v)=>s+v,0)):[a[0][0]+a[1][0],a[0][1]+a[1][1]]
  return a.map((row,i)=>row.map((v,j)=>v/(sums[axis==='row'?i:j]+epsilon)))
}
export function finiteMix(steps=20,order='column-row',epsilon=0,x=[1,-1]) {
  if(![1,2,5,20,100].includes(steps)||!['column-row','row-column'].includes(order)||![0,1e-6].includes(epsilon)||x.length!==2||!x.every(Number.isFinite))throw new RangeError('Invalid finite normalization inputs')
  let a=[[1,1],[1,Math.exp(-20)]]
  if(order==='column-row'){
    for(let i=0;i<steps;i++)a=normalize(normalize(a,'column',epsilon),'row',epsilon)
  }else{
    a=a.map(row=>{const s=row.reduce((sum,v)=>sum+v,0);return row.map(v=>v/s+epsilon)})
    a=normalize(a,'column',epsilon)
    for(let i=1;i<steps;i++)a=normalize(normalize(a,'row',epsilon),'column',epsilon)
  }
  return mixingStats(a,x)
}
export function dynamicMix(k=10) {
  if(!Number.isFinite(k)||k<0||k>20)throw new RangeError('Invalid slope')
  const stats=idealMix(.5,1,[1,0]),jacobian=[[.5+k/4,.5-k/4],[.5-k/4,.5+k/4]]
  return {...stats,jacobian,jacobianNorm:spectral2(jacobian),k}
}
