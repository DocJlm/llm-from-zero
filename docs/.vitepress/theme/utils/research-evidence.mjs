// Finite calculations on reported numbers or authored bases; no semantic fact-checking.
const need=(condition,message)=>{if(!condition)throw Error(message)}
const gcd=(a,b)=>{a=Math.abs(a);while(b)[a,b]=[b,a%b];return a||1}
const fraction=(n,d)=>{need(Number.isSafeInteger(n)&&Number.isSafeInteger(d)&&d>0,'invalid_fraction');const g=gcd(n,d);return d/g===1?String(n/g):`${n/g}/${d/g}`}
export const fractionNumber=text=>{const [n,d=1]=text.split('/').map(Number);return n/d}
const tenths=text=>{need(typeof text==='string'&&/^\d{1,4}(?:\.\d)?$/.test(text),'invalid_reported_rate');const [n,d='0']=text.split('.');const value=Number(n)*10+Number(d);need(value>0,'nonpositive_rate');return value}

export function rateEvidence(input,basis='throughput'){
  need(['throughput','time'].includes(basis),'invalid_basis')
  need(input?.schema==='lab116.numeric-inputs.v1','invalid_schema')
  const a=tenths(input.throughput.baseline),b=tenths(input.throughput.method)
  const rates={method_over_baseline:fraction(b,a),throughput_relative_increase:fraction(b-a,a),fixed_work_time_relative_reduction:fraction(b-a,b)}
  return {basis,reported_baseline:input.throughput.baseline,reported_method:input.throughput.method,rates,
    selected_fraction:basis==='throughput'?rates.throughput_relative_increase:rates.fixed_work_time_relative_reduction,
    formula:basis==='throughput'?`(${input.throughput.method} − ${input.throughput.baseline}) / ${input.throughput.baseline}`:`1 − ${input.throughput.baseline} / ${input.throughput.method}`,
    assumption:basis==='throughput'?'原吞吐作分母；保持脚注报告条件':'额外假设工作量固定，只计逆吞吐对应的时间',
    origin:'calculation_on_transcribed_author_reported_values',model_execution:false}
}

export function formulaEvidence(p=2,relation='same'){
  need([1,2].includes(p),'unsupported_dimension')
  need(['same','orthogonal','tilted'].includes(relation),'unsupported_relation')
  // Each V direction is (a e_i + b e_{i+2}) / 5. Keep all squared quantities in units of 1/25.
  const [a,b]=relation==='same'?[5,0]:relation==='orthogonal'?[0,5]:[3,4]
  const total=p*a*a,distance2=25*p-total
  const definition=fraction(total,25*p),derived=fraction(25*p-distance2,25*p),printed=fraction(25-distance2,25*p)
  const unit=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]
  const U=unit.slice(0,p)
  const V=U.map((u,i)=>u.map((x,j)=>(a*x+b*unit[i+2][j])/5))
  return {p,relation,sum_sigma_squared:fraction(total,25),distance_squared:fraction(distance2,25),from_definition:definition,derived_expression:derived,printed_expression:printed,
    printed_matches_definition_for_this_case:definition===printed,
    bases:{U,V},difference:fraction(p-1,p),
    singular_values:Array(p).fill(a/5),origin:'author_constructed_orthonormal_bases_in_R4',model_execution:false}
}
