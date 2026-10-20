const need=(condition,message)=>{if(!condition)throw Error(message)}
export function archivedRecord(data,id='saved_check_path'){
  const found=data.archive.cases.find(c=>c.id===id)
  need(found,'unknown_archive')
  return structuredClone(found)
}
export function intervalRecord(data,id='wide_near_zero'){
  const found=data.report.cases.find(c=>c.id===id)
  need(found,'unknown_scenario')
  const c=structuredClone(found)
  // These five retained scenarios share a fixed viewport. Do not silently clip new inputs.
  const values=[c.estimate,...c.bounds,...c.zero_test.interval,...c.equivalence_test.interval]
  need(values.every(v=>Number.isFinite(v)&&v>=-.6&&v<=.6),'outside_fixed_view')
  return c
}
export function intervalPosition(value){
  need(Number.isFinite(value)&&value>=-.6&&value<=.6,'outside_fixed_view')
  return 70+(value+.6)/1.2*480
}
export function decisionText(value,kind){
  need(['zero','equivalence'].includes(kind),'unknown_decision')
  need(value===true||value===false||value===null,'invalid_decision')
  if(value===null)return '临界位置，需精度复核'
  return kind==='zero'?(value?'拒绝零差异':'未拒绝零差异'):(value?'支持所设范围内等效':'尚不支持等效')
}
