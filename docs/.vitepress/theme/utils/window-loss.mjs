export function compareWindow(data,policy,step) {
  if (!['last_assistant','all_assistant'].includes(policy)||!Number.isInteger(step)||step<1)
    throw new RangeError('unknown training condition')
  const [last,all]=[data.last_assistant.windows[step-1],data.all_assistant.windows[step-1]]
  if(!last||!all||last.update!==step||all.update!==step||last.microbatches.length!==all.microbatches.length)
    throw new Error('unpaired update')
  const selected=data[policy].windows[step-1]
  const rows=selected.microbatches.map((row,i)=>{
    const short=last.microbatches[i],long=all.microbatches[i]
    if(short.id!==long.id||![short,long].every(r=>Number.isInteger(r.tokens)&&r.tokens>0&&Number.isFinite(r.nll)&&r.nll>=0)||long.tokens<short.tokens)
      throw new Error('unpaired record')
    return {...row,extra:long.tokens-short.tokens,recordMean:row.nll/row.tokens}
  })
  const sum=key=>rows.reduce((v,r)=>v+r[key],0)
  const nll=sum('nll'),targets=sum('tokens'),extra=sum('extra')
  if(!targets||targets!==selected.targets||extra!==all.targets-last.targets||Math.abs(nll/targets-selected.mean_nll)>1e-10)
    throw new Error('inconsistent reduction')
  return {rows,nll,targets,extra,tokenMean:nll/targets,recordMean:sum('recordMean')/rows.length}
}
