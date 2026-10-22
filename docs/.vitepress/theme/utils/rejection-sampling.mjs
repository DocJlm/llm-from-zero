export const PRESETS = [
  {id:'overlap',label:'先看重叠部分',p:'0.5, 0.3, 0.2',q:'0.2, 0.5, 0.3'},
  {id:'uniform',label:'高熵，也能全接受',p:'0.333333333333, 0.333333333333, 0.333333333334',q:'0.333333333333, 0.333333333333, 0.333333333334'},
  {id:'worse',label:'RS也可能更差',p:'0.9, 0.05, 0.05',q:'0.34, 0.33, 0.33'},
  {id:'zero',label:'候选概率为零',p:'0.5, 0.5, 0',q:'0, 0, 1'},
  {id:'certain',label:'相同的确定分布',p:'1, 0, 0',q:'1, 0, 0'}
]
export const decimal=x=>Number.isFinite(x)?x.toFixed(6):'—'
export function parseDistribution(text){
 const tokens=String(text).split(/[,，]/).map(x=>x.trim())
 if(tokens.length!==3||tokens.some(x=>!x||!/^(?:\d+(?:\.\d*)?|\.\d+)$/.test(x)))throw new Error('请输入三个非负小数，用逗号分隔。')
 const values=tokens.map(Number)
 if(values.some(x=>!Number.isFinite(x)||x<0||x>1)||Math.abs(values.reduce((a,b)=>a+b,0)-1)>1e-9)throw new Error('每项必须在0与1之间，三项相加必须为1；这里不会自动归一化。')
 return values
}
export function step(p,q){
 const joint=p.map((x,i)=>Math.min(x,q[i])),residualMass=p.map((x,i)=>Math.max(0,x-q[i]))
 const accepted=joint.reduce((a,b)=>a+b,0),rejected=residualMass.reduce((a,b)=>a+b,0)
 const residual=rejected>0?residualMass.map(x=>x/rejected):null
 const output=joint.map((x,i)=>x+residualMass[i])
 const chosen=q.indexOf(Math.max(...q))
 const entropy=-p.reduce((s,x)=>s+(x?x*Math.log(x):0),0)
 return {p,q,joint,residualMass,residual,output,accepted,rejected,tv:rejected,to:p[chosen],chosen,entropy}
}
export function distribution(pText,qText){
 try{return {valid:true,...step(parseDistribution(pText),parseDistribution(qText))}}
 catch(error){return {valid:false,error:error.message}}
}
const target=h=>!h.length?[.9,.1]:h.length===1?(h[0]===0?[.75,.25]:[.9,.1]):[(2*h[0]+h[1]+1)/5,1-(2*h[0]+h[1]+1)/5]
const draft=h=>!h.length?[.5,.5]:(h[0]===0?[.75,.25]:[.1,.9])
export function chainExample(oldBonus=false){
 const output=Array(8).fill(0),lengths=Array(3).fill(0)
 function fill(h,mass){
  if(h.length===3){output[4*h[0]+2*h[1]+h[2]]+=mass;return}
  target(h).forEach((p,y)=>fill([...h,y],mass*p))
 }
 for(let a=0;a<2;a++)for(let b=0;b<2;b++){
  const ys=[a,b];let active=draft([])[a]*draft([a])[b]
  for(let i=0;i<2;i++){
   const h=ys.slice(0,i),p=target(h),q=draft(h),accept=Math.min(1,p[ys[i]]/q[ys[i]])
   if(accept<1){const branch=active*(1-accept);lengths[i]+=branch;const rs=step(p,q);rs.residual.forEach((r,y)=>fill([...h,y],branch*r))}
   active*=accept
  }
  lengths[2]+=active;target(oldBonus?ys.slice(0,1):ys).forEach((p,y)=>fill([...ys,y],active*p))
 }
 const expected=[];for(let a=0;a<2;a++)for(let b=0;b<2;b++)for(let c=0;c<2;c++)expected.push(target([])[a]*target([a])[b]*target([a,b])[c])
 const mean=lengths.reduce((s,p,i)=>s+i*p,0)
 return {output,expected,lengths,mean,blockOutput:1+mean,maxError:Math.max(...output.map((x,i)=>Math.abs(x-expected[i]))),
  firstAccept:.6,secondConditional:13/15,secondMarginal:.6,jointSecond:.52,wrongMean:.6+.6*.6}
}
