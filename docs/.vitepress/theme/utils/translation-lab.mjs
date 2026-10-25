// Original teaching calculations. No model output, training, or automatic judge.
export function noticeExample({negation=false,unit=false,variable=false,quantityType=false,missing=false}={}) {
  const notice=`会员${negation?'可以':'不得'}在8${unit?'天':'小时'}内续期通行证${variable?'{ticket_id}':'{pass_id}'}。`
  const document={notice,id:'{pass_id}',qty:quantityType?'8':8,allowed:false}
  const gates={semantic:!missing&&!negation&&!unit&&!variable,placeholder:!missing&&!variable,structure:!missing&&!quantityType}
  return {notice,output:missing?'':JSON.stringify(document,null,2),gates,joint:Object.values(gates).every(Boolean),denominator:1}
}
function distribution(p) {
  if(!Array.isArray(p)||p.length<2||p.some(v=>typeof v!=='number'||!Number.isFinite(v)||v<0)||Math.abs(p.reduce((a,b)=>a+b,0)-1)>1e-10)throw Error('A finite probability distribution is required')
}
export function relativeEntropy(p,q) {
  distribution(p);distribution(q);if(p.length!==q.length)throw Error('Distributions need the same vocabulary')
  return p.reduce((sum,v,i)=>sum+(v===0?0:q[i]===0?Infinity:v*Math.log(v/q[i])),0)
}
export function klExample(percent=98) {
  if(!Number.isInteger(percent)||percent<1||percent>98)throw Error('Student probability must be 1..98 percent')
  const teacher=[.49,.49,.02],student=[percent/100,(99-percent)/100,.01]
  return {teacher,student,forward:relativeEntropy(teacher,student),reverse:relativeEntropy(student,teacher)}
}
export function packedBudget({rows=1024,columns=128,bits=4,group=64,other=2048,metadata=4096}={}) {
  if(![rows,columns,group,other,metadata].every(Number.isSafeInteger)||rows<1||columns<1||group<1||other<0||metadata<0||![4,8].includes(bits))throw Error('Invalid storage dimensions')
  const groupsPerRow=Math.ceil(columns/group),groups=rows*groupsPerRow,paddedWeights=groups*group,weights=rows*columns
  const packed=Math.ceil(paddedWeights*bits/8),scales=groups*4,unquantized=other*4,total=packed+scales+unquantized+metadata,fp32=(weights+other)*4
  if(!Number.isSafeInteger(total)||!Number.isSafeInteger(fp32))throw Error('Storage budget exceeds exact integer range')
  return {weights,paddedWeights,padding:paddedWeights-weights,groups,packed,scales,unquantized,metadata,total,fp32,ratio:fp32/total}
}
export const showNumber=(n,digits=4)=>Number.isFinite(n)?n.toFixed(digits):'∞'
export const showBytes=n=>n.toLocaleString('en-US')
