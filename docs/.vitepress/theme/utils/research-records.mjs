const need=(condition,message)=>{if(!condition)throw Error(message)}
export function integrityRecord(data,{state='unchanged',basis='internal_only'}={}){
  const item=data.integrity_cases.find(c=>c.id===state)
  need(item,'unknown_packet_state')
  const outcome=item.outcomes.find(o=>o.mode===basis)
  need(outcome,'unknown_verification_basis')
  return structuredClone({packet:item,outcome,anchor:data.anchor})
}
export function resourceRecord(data,state='unknown_end'){
  const item=data.resource_states.find(c=>c.id===state)
  need(item,'unknown_resource_state')
  const result=structuredClone(item)
  result.rows=result.fixture.segments.filter(r=>r.status!=='planned').map(r=>{
    const stop=r.end===null?r.last_observed:r.end
    need(Number.isFinite(r.start)&&Number.isFinite(stop)&&r.start>=-20&&stop<=240&&r.start<=stop,'outside_timeline')
    return {...r,stop,lowerBound:r.end===null}
  })
  result.planned=result.fixture.segments.filter(r=>r.status==='planned')
  return result
}
export function timelinePosition(value){
  need(Number.isFinite(value)&&value>=-20&&value<=240,'outside_timeline')
  return 118+(value+20)/260*494
}
