const need=(condition,message)=>{if(!condition)throw Error(message)}
function caseRecord(data,{dtype='float64',fan=false,merge=true,zero=false}={}){
  need(['float64','float32'].includes(dtype),'unsupported_dtype')
  need([fan,merge,zero].every(x=>typeof x==='boolean'),'invalid_case_flag')
  const matches=data.cases.filter(c=>c.dtype===dtype&&c.fan_in_fan_out===fan&&c.merge_weights===merge&&c.zero_b_control===zero)
  need(matches.length===1,'no_unique_recorded_case')
  return structuredClone(matches[0])
}
export function sensitivityRecord(data,{zero=true,reference='missing'}={}){
  need(['declared','missing','double'].includes(reference),'unsupported_reference')
  const run=caseRecord(data,{zero}),state=run.states.find(s=>s.operation==='initial_forward')
  const control=reference==='declared'?null:run.sensitivity_controls.find(c=>c.reference_variant===reference)
  need(reference==='declared'||control,'missing_control_record')
  const expected=control?control.rounded_wrong_reference:state.rounded_reference
  const comparison=control?control.comparison:state.output_comparison
  const rows=state.output.flatMap((row,i)=>row.map((actual,j)=>({
    input:i+1,output:j+1,actual,expected:expected[i][j],error:comparison.absolute_errors[i][j],
    allowed:comparison.allowed_errors[i][j],passed:comparison.coordinate_pass[i][j]
  })))
  return {zero,reference,wrong_reference:reference!=='declared',dtype:run.dtype,
    actual:state.output,expected,comparison,rows,passed_coordinates:rows.filter(r=>r.passed).length,
    scope:'read retained initial-forward observations and authored comparison references; not a new execution'}
}
export function traceRecord(data,{dtype='float64',fan=false,merge=true,step='eval_once'}={}){
  const run=caseRecord(data,{dtype,fan,merge}),state=run.states.find(s=>s.operation===step)
  need(state,'unsupported_recorded_step')
  return {dtype,fan,merge,step,states:run.states,current:state,
    scope:'read retained mode transitions; no optimizer step or new execution'}
}
export function displayValue(value){
  need(typeof value==='number'&&Number.isFinite(value),'invalid_numeric_record')
  return value===0?'0':Number(value.toPrecision(7)).toString()
}
