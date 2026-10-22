// Original eight-layer illustration, not measurements or GLM hidden states.
export const ORIGINAL_SETS=[[0,1],[0,1],[2,3],[2,3],[0,3],[0,3],[1,2],[1,2]]
export const VALUES=[1,0,-1,2]
export const PATTERNS=[{id:'full',label:'8层都计算',pattern:'FFFFFFFF'},
 {id:'half',label:'每2层计算一次',pattern:'FSFSFSFS'},
 {id:'quarter',label:'每4层计算一次',pattern:'FSSSFSSS'}]
function attend(layer,indices){
 const logits=[.1*layer,.4,-.1*layer,.2*layer],weights=indices.map(i=>Math.exp(logits[i]))
 return weights.reduce((s,w,i)=>s+w*VALUES[indices[i]],0)/weights.reduce((a,b)=>a+b,0)
}
export function reuse(pattern){
 if(!/^F[FS]{7}$/.test(pattern))throw new Error('示意需要8层，第一层必须计算索引。')
 let anchor=0
 const rows=[...pattern].map((kind,layer)=>{
  if(kind==='F')anchor=layer
  const indices=ORIGINAL_SETS[anchor],own=ORIGINAL_SETS[layer],baseline=attend(layer,own),actual=attend(layer,indices)
  return {layer,kind,anchor,indices,own,baseline,actual,error:Math.abs(actual-baseline),overlap:own.filter(i=>indices.includes(i)).length/own.length}
 })
 return {rows,full:[...pattern].filter(x=>x==='F').length,shared:[...pattern].filter(x=>x==='S').length,
  maxError:Math.max(...rows.map(r=>r.error)),changed:rows.filter(r=>r.error>1e-12).length}
}
