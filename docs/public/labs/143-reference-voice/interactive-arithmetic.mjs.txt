// Original condensed prefix graph and affine-density arithmetic; no neural inference.
const integer=(x,a,b)=>Number.isInteger(x)&&x>=a&&x<=b
export function prefixSources({frame=0,layers=1,peek=false}={}){
 if(!integer(frame,0,3)||!integer(layers,1,3)||typeof peek!=='boolean')throw new RangeError('Invalid prefix inputs')
 const labels=['音色条件','文字与节奏','起始标记','输入帧0','输入帧1','输入帧2'],row=frame+2
 const matrix=Array.from({length:6},(_,q)=>Array.from({length:6},(_,k)=>q<2?(peek||k<2):(k<2||k<=q)))
 let deps=Array.from({length:6},(_,i)=>new Set([i]))
 for(let depth=0;depth<layers;depth++)deps=matrix.map(allowed=>new Set(allowed.flatMap((yes,k)=>yes?[...deps[k]]:[])))
 const reachable=[...deps[row]].sort((a,b)=>a-b),forbidden=reachable.filter(i=>i>row)
 return {matrix,labels,row,reachable,forbidden,leaked:forbidden.length>0,ruleInvalid:peek,sourceCount:reachable.length,forbiddenCount:forbidden.length,target:`预测帧${frame}`,sources:labels.map((label,i)=>({index:i,label,role:forbidden.includes(i)?'leaked':reachable.includes(i)?'visible':'blocked'}))}
}
export const AFFINE_SCALES=Object.freeze([-2,-1,-.5,.5,1,2])
export function affineDensity({mu=0,sigma=1,scale=.5,shift=0,omit=false}={}){
 if(![-1,0,1].includes(mu)||![.5,1,2].includes(sigma)||!AFFINE_SCALES.includes(scale)||![-1,0,1].includes(shift)||typeof omit!=='boolean')throw new RangeError('Invalid affine inputs')
 const mean=scale*mu+shift,std=Math.abs(scale)*sigma,variance=std*std,kl=.5*(mean*mean+variance-1-Math.log(variance)),mass=omit?Math.abs(scale):1,average=kl+(omit?Math.log(Math.abs(scale)):0),point=-Math.log(std)+.5*mean*mean
 const lo=Math.min(-4,mean-4*std),hi=Math.max(4,mean+4*std),pdf=(x,m,s)=>Math.exp(-.5*((x-m)/s)**2)/(s*Math.sqrt(2*Math.PI)),peak=Math.max(pdf(0,0,1),mass*pdf(mean,mean,std))*1.15
 const points=Array.from({length:161},(_,i)=>{const x=lo+(hi-lo)*i/160;return {x,reference:pdf(x,0,1),transformed:mass*pdf(x,mean,std)}})
 return {mean,std,variance,kl,mass,average,point,lo,hi,peak,points,validDensity:!omit||Math.abs(scale)===1}
}
