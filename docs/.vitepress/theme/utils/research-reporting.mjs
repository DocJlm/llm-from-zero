export const splitNames={all:'全部材料 · 描述性合并',development:'开发材料',confirmation:'确认材料'}
export const metricNames={complete:'全部指定段落齐全的题',micro:'所有指定段落合并计数',macro:'每题覆盖比例先算再平均'}
export const numericNames={matched:'声明数值相符',mismatch:'声明数值不符',not_checked:'没有数值探针'}
export function sameValue(a,b){
  if(typeof a==='number'&&typeof b==='number')return Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-9
  return typeof a===typeof b&&a===b
}
export function claimView(data,id){
  const row=data.claims.find(c=>c.id===id)
  if(!row)throw Error('unknown claim')
  const checks=row.checks.map(c=>{
    const fact=data.facts[c.fact]
    if(!fact)throw Error('unknown fact')
    return {...c,actual:fact.value,matched:sameValue(fact.value,c.expected),factDetail:fact}
  })
  return {...row,checks,numeric_status:checks.length?(checks.every(c=>c.matched)?'matched':'mismatch'):'not_checked',semantic_status:'not_evaluated'}
}
export function coverageView(data,split='all',metric='complete'){
  if(!Object.hasOwn(splitNames,split)||!Object.hasOwn(metricNames,metric))throw Error('unknown coverage view')
  const source=data.questions.filter(r=>split==='all'||r.split===split)
  const ids=[...new Set(source.map(r=>r.question_id))]
  const rows=ids.map(id=>{
    const pair=source.filter(r=>r.question_id===id)
    if(pair.length!==2)throw Error('missing policy partner')
    const out={id,parent:pair[0].parent_id,answerable:pair[0].answerable}
    for(const policy of ['atomic','adjacent']){
      const r=pair.find(r=>r.policy===policy)
      if(!r||r.answerable!==out.answerable)throw Error('mismatched policy partner')
      const required=[...new Set(r.required_ids)],retained=new Set(r.retained_ids)
      if(r.answerable&&!required.length)throw Error('empty reference for answerable question')
      const covered=required.filter(id=>retained.has(id)).length
      out[policy]={covered,required:required.length,complete:r.answerable?covered===required.length:null,
                   coverage:r.answerable?covered/required.length:null}
    }
    return out
  })
  const answerable=rows.filter(r=>r.answerable)
  if(!answerable.length)throw Error('no answerable questions')
  const totals={}
  for(const policy of ['atomic','adjacent']){
    const n=answerable.length,full=answerable.filter(r=>r[policy].complete).length
    const covered=answerable.reduce((v,r)=>v+r[policy].covered,0),required=answerable.reduce((v,r)=>v+r[policy].required,0)
    const macro=answerable.reduce((v,r)=>v+r[policy].coverage,0)/n
    totals[policy]={n,full,covered,required,macro,
      value:metric==='complete'?full/n:metric==='micro'?covered/required:macro,
      label:metric==='complete'?`${full} / ${n} 题`:metric==='micro'?`${covered} / ${required} 段`:`${n} 个逐题比例的平均`}
  }
  const delta=totals.adjacent.value-totals.atomic.value
  return {rows,answerable,unknown:rows.filter(r=>!r.answerable),totals,deltaPP:100*delta,
          relativePercent:totals.atomic.value?100*delta/totals.atomic.value:null,modelAccuracy:null}
}
