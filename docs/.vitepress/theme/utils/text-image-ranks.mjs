export const depths=[1,2,4]
export function rankColumns(data,model,k) {
  const {images,captions,models}=data
  if(!['siglip','clip'].includes(model)||!depths.includes(k)) throw new RangeError('未保存的模型或深度')
  const scores=models[model].scores
  if(scores.length!==images.length || scores.some(r=>r.length!==captions.length||!r.every(Number.isFinite)))
    throw new RangeError('缺少图文配对分数')
  const rows=captions.map(({id},j)=>{
    const order=images.map((image,i)=>({
      id:image.id,score:scores[i][j],positive:'text_'+image.concept===id,
      view:image.view,concept:image.concept
    })).sort((a,b)=>b.score-a.score || (a.id<b.id?-1:a.id>b.id?1:0))
    const top=order.slice(0,k)
    return {id,top,found:top.filter(x=>x.positive).length,total:order.filter(x=>x.positive).length}
  })
  return {rows,hits:rows.filter(r=>r.found>0).length,covered:rows.reduce((n,r)=>n+r.found,0),
          total:rows.reduce((n,r)=>n+r.total,0)}
}
