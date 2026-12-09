import { selectionView } from './assistant-research.mjs'

export const policies=['atomic','adjacent']
export const fields={
  once_anywhere:'不同段号',
  hits:'逐题逐段',
  complete:'证据齐全的题',
  mean_coverage:'每题比例的平均'
}

function gcd(a,b) { return b ? gcd(b,a%b) : a }

function meanFraction(ratios) {
  if(!ratios.length) return null
  let n=0,d=1
  for(const [a,b] of ratios){
    n=n*b+a*d
    d*=b
    const g=gcd(n,d)
    n/=g
    d/=g
  }
  d*=ratios.length
  const g=gcd(n,d)
  return [n/g,d/g]
}

export function totals(data,split) {
  if(!['development','confirmation','all'].includes(split))throw new RangeError('unknown split')
  const selected=data.questions.filter(q=>split==='all'||q.policies.atomic.metric.split===split)
  const uses=new Map(), stats={}
  const rows=selected.map(q=>{
    const refs=q.policies.atomic.metric
    const needed=refs.required_ids
    if(new Set(needed).size!==needed.length||refs.answerable!==(needed.length>0))throw new Error('invalid references')
    const found={}
    for(const policy of policies){
      const saved=q.policies[policy]
      if(saved.metric.split!==refs.split||JSON.stringify(saved.metric.required_ids)!==JSON.stringify(needed)){
        throw new Error('reference mismatch')
      }
      const ids=selectionView(data,q.question_id,policy).retained
      if(JSON.stringify(ids)!==JSON.stringify(saved.retained_ids))throw new Error('inconsistent packet')
      found[policy]=needed.filter(id=>ids.includes(id))
    }
    for(const id of needed){
      if(!Object.hasOwn(data.paragraphs,id))throw new Error('missing paragraph')
      if(!uses.has(id))uses.set(id,[])
      uses.get(id).push({key:q.question_id,query:q.query,
        atomic:found.atomic.includes(id),adjacent:found.adjacent.includes(id)})
    }
    return {key:q.question_id,needed,found,answerable:refs.answerable}
  })
  const answerable=rows.filter(r=>r.answerable)
  for(const policy of policies){
    const pairs=answerable.map(r=>[r.found[policy].length,r.needed.length])
    const sum=i=>pairs.reduce((n,p)=>n+p[i],0)
    const unknown=selected.filter(q=>!q.policies[policy].metric.answerable)
    stats[policy]={
      once_anywhere:[[...uses.values()].filter(list=>list.some(r=>r[policy])).length,uses.size],
      hits:[sum(0),sum(1)],
      complete:[pairs.filter(([a,b])=>a===b).length,pairs.length],
      mean_coverage:meanFraction(pairs),
      limitation:[unknown.filter(q=>q.policies[policy].metric.limitation_present).length,unknown.length]
    }
  }
  const changed=answerable.filter(r=>JSON.stringify(r.found.atomic)!==JSON.stringify(r.found.adjacent))
  return {stats,uses,ids:[...uses.keys()].sort(),changed}
}

export function admission(data,id,policy,step){
  const {current}=selectionView(data,id,policy,step)
  if(!current||current.status==='after_budget_cut')return null
  const before=selectionView(data,id,policy,step-1)
  const fresh=current.unit.filter(k=>!before.retained.includes(k))
  if(JSON.stringify(current.fresh)!==JSON.stringify(fresh))throw new Error('deduplication mismatch')
  const bytes=fresh.reduce((n,k)=>n+new TextEncoder().encode(data.paragraphs[k]).length,0)
  if(bytes!==current.fresh_text_utf8)throw new Error('UTF-8 count mismatch')
  const count=before.retained.length+fresh.length, size=before.bytes+bytes
  return {priorCount:before.retained.length,priorBytes:before.bytes,fresh:fresh.length,bytes,count,size,
          overCount:Math.max(0,count-8),overBytes:Math.max(0,size-1200)}
}
