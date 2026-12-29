export const examples = { lexical:['T01','T02','T03'], dense:['T05','T03','T01'] }
export const constants = [0,1,2,60]
function gcd(a,b) { return b ? gcd(b,a%b) : a }
function label(n,d) { return d===1 ? String(n) : n+'/'+d }

export function combine(routes,c,repeat=false) {
  if(!constants.includes(c) || typeof repeat!=='boolean') throw new RangeError('只用给定的融合参数')
  const {lexical,dense}=routes
  const rows=new Map()
  for (const list of repeat?[lexical,dense,lexical]:[lexical,dense]){
    if(new Set(list).size!==list.length || list.length>32) throw new RangeError('单路候选无效')
    for(const [i,key] of list.entries()){
      const old=rows.get(key)||{n:0,d:1,parts:[]}
      const den=c+i+1
      const n=old.n*den+old.d, d=old.d*den
      const f=gcd(n,d)
      rows.set(key,{n:n/f,d:d/f,parts:[...old.parts,label(1,den)]})
    }
  }
  return Array.from(rows,([id,r])=>({id,...r,sum:label(r.n,r.d)}))
    .sort((a,b)=>b.n*a.d-a.n*b.d || (a.id<b.id?-1:a.id>b.id?1:0))
}

export function trace(budget,id) {
  const fused=combine(budget.routes,60)
  const place=ids=>ids.indexOf(id)+1 || null
  const row=fused.find(x=>x.id===id)
  const pair=budget.hits.find(x=>x.id===id)
  const delivered=place(budget.final)
  return {
    lexical:place(budget.routes.lexical), dense:place(budget.routes.dense),
    fusion:place(fused.map(r=>r.id)), fraction:row?.sum??null,
    pool:place(budget.pool), reranked:place(budget.hits.map(r=>r.id)), delivered,
    score:pair?.score??null, removed:pair?.removed??null,
    status:delivered?'进入最终列表':pair?'重排后未入选':row?'未进入重排池':'两路都未召回'
  }
}
