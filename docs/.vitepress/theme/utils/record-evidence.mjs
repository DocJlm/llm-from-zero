// Read the verified examples only. No local files or measurements are collected by the browser.
const need=(condition,message)=>{ if(!condition)throw Error(message) }
export const evidenceKinds=['last_observation','release_confirmed']
export const variants=['unaltered','content_only','content_and_updated_hash','omitted_file_and_entry','substitute_name']

export function timeRange(start,stop){
  need([start,stop].every(Number.isInteger)&&start>=-20&&stop>=start&&stop<=240,'invalid_interval')
  return {left:100*(start+20)/260+'%',width:100*(stop-start)/260+'%'}
}

export function releaseView(data,source,second,kind){
  need(Number.isInteger(second)&&second>=150&&second<=180,'invalid_time')
  need(evidenceKinds.includes(kind),'invalid_evidence')
  const sample=data.samples[second-150]
  need(sample?.second===second&&source.provenance==='author_assumptions_not_observed_hardware_or_model_runs','invalid_source')
  const r=structuredClone(sample[kind])
  const confirmed=kind==='release_confirmed'
  need(r.last_observed===(confirmed?null:second)&&r.end===(confirmed?second:null)&&
    r.observed_allocations_complete===confirmed&&r.gpu_a.complete_for_observed_segments===confirmed,'inconsistent_end')
  const rows=source.segments.filter(s=>s.status!=='planned').map(s=>{
    const row={...s}
    if(s.id==='c-allocation')Object.assign(row,{status:r.status_of_C,end:r.end,last_observed:r.last_observed})
    const stop=row.end??row.last_observed
    return {...row,stop,open:row.end===null,bar:timeRange(row.start,stop)}
  })
  const bands=r.intervals.map(([a,b])=>timeRange(a,b))
  need(rows.length===6&&rows.filter(x=>x.open).length===(confirmed?0:1),'unexpected_allocation_count')
  return {second,kind,confirmed,rows,bands,record:r,source:sample.source}
}

export function packetView(data,variant){
  need(variants.includes(variant),'invalid_packet')
  const matches=data.variants.filter(row=>row.variant===variant)
  need(matches.length===1,'missing_or_duplicate_packet')
  const {check,listed}=structuredClone(matches[0])
  const passes=[check.internal_consistency,check.manifest_matches_saved,check.exact_file_set]
  need(passes.every(x=>typeof x==='boolean') && check.accepted===passes.every(Boolean),'invalid_verdict')
  need(check.manifest_matches_saved===(check.manifest_sha256===data.anchor),'wrong_reference')
  need(check.exact_file_set===(check.missing.length===0&&check.extra.length===0),'wrong_file_set')
  return {variant,listed,passes,check,anchor:data.anchor}
}
