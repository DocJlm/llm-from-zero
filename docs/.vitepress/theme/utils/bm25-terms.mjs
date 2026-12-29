// Inputs are token lists, using the term boundaries from the four-document exercise.
const docs = {
  D1:['更新','次数'], D2:['更新','更新','更新','次数'],
  D3:['学习率','初值'], D4:['更新','说明','说明','说明']
}
export const terms = Object.freeze(['更新','次数','学习率'])
export const scales = Object.freeze([0,1.2,2])
export const lengths = Object.freeze([0,.75,1])

function rank(collection, query, k1, b) {
  const rows=Object.entries(collection)
  const N=rows.length
  const avg=rows.reduce((sum,[,tokens])=>sum+tokens.length,0)/N
  const postings=query.map(term=>{
    const hits=rows.map(([id,tokens])=>({id,tf:tokens.filter(t=>t===term).length})).filter(h=>h.tf)
    const df=hits.length
    const idf=Math.log1p((N-df+.5)/(df+.5))
    return {term,hits,df,idf}
  })
  const matches=new Set(postings.flatMap(p=>p.hits.map(h=>h.id)))
  const ranked=rows.filter(([id])=>matches.has(id)).map(([id,tokens])=>{
    const B=1-b+b*tokens.length/avg
    const pieces=postings.map(({term,hits,idf})=>{
      const tf=hits.find(h=>h.id===id)?.tf || 0
      const value=tf ? idf*(tf*(k1+1)/(tf+k1*B)) : 0
      return {term,tf,value}
    })
    return {id,B,pieces,score:pieces.reduce((sum,row)=>sum+row.value,0)}
  }).sort((x,y)=>y.score-x.score || (x.id<y.id ? -1 : x.id>y.id ? 1 : 0))
  return {N,avg,postings,ranked}
}

export function searchTerms(query,k1,b) {
  if(!Array.isArray(query) || !query.every(t=>terms.includes(t)) || !scales.includes(k1) || !lengths.includes(b))
    throw new RangeError('仅计算本练习的词和参数')
  return rank(docs,terms.filter(term=>query.includes(term)),k1,b)
}

export function visibleStats(actor,changed) {
  if(!['learner','teacher'].includes(actor)||typeof changed!=='boolean') throw new RangeError('请选查询者和资料版本')
  const allowed={P1:['更新'],P2:['次数']}
  if (actor==='teacher') allowed.H=changed ? ['说明','说明','说明','说明'] : ['更新','更新']
  return rank(allowed,['更新'],1.2,.75)
}
