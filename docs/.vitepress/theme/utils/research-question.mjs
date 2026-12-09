// Finite author-defined teaching table. Exact small integer fractions, no model or database.
const need=(ok,message)=>{if(!ok)throw new Error(message)}
const gcd=(a,b)=>{a=Math.abs(a);while(b)[a,b]=[b,a%b];return a||1}
const rat=(n,d=1)=>{need(Number.isSafeInteger(n)&&Number.isSafeInteger(d)&&d>0,'invalid_fraction');const g=gcd(n,d);return [n/g,d/g]}
const add=(a,b)=>rat(a[0]*b[1]+b[0]*a[1],a[1]*b[1])
const mul=(a,b)=>rat(a[0]*b[0],a[1]*b[1])
const str=x=>x===null?null:x[1]===1?String(x[0]):x.join('/')
export const asNumber=x=>{need(typeof x==='string'&&/^-?\d+(\/\d+)?$/.test(x),'invalid_fraction_text');const [n,d=1]=x.split('/').map(Number);need(d>0,'zero_denominator');return n/d}
export const q6States={timeout:{state:'timeout',success:null},not_run:{state:'not_run',success:null},success:{state:'complete',success:true},failure:{state:'complete',success:false}}
export function researchExample(input,{weighting='question',q6}={}){
  need(input?.origin==='author_defined_counting_example_not_model_results','invalid_origin')
  need(['question','parent'].includes(weighting),'invalid_weighting')
  const rows=structuredClone(input.cases);need(Array.isArray(rows)&&rows.length===8,'expected_eight_cases')
  need(new Set(rows.map(x=>x.question_id)).size===rows.length,'duplicate_question')
  const target=rows.find(x=>x.question_id==='Q6');need(target,'missing_Q6')
  if(q6!==undefined){
    need(typeof q6==='string'&&Object.hasOwn(q6States,q6),'invalid_q6_state')
    target.B={...q6States[q6]}
  } else {
    q6=Object.keys(q6States).find(k=>q6States[k].state===target.B?.state&&q6States[k].success===target.B?.success)
    need(q6!==undefined,'invalid_q6_input')
  }
  const parentIds=[...new Set(rows.map(x=>x.parent_id))];need(parentIds.length===3,'expected_three_parents')
  const sizes=Object.fromEntries(parentIds.map(p=>[p,rows.filter(x=>x.parent_id===p).length]))
  const counts=Object.fromEntries(['A','B'].map(c=>[c,{complete:0,timeout:0,not_run:0,success:0,planned:rows.length}]))
  const cells=rows.map(row=>{
    const bounds={};for(const c of ['A','B']){const v=row[c];need(v&&['complete','timeout','not_run'].includes(v.state),'invalid_state');need(v.state==='complete'?typeof v.success==='boolean':v.success===null,'invalid_label');counts[c][v.state]++;counts[c].success+=Number(v.success===true);bounds[c]=v.state==='not_run'?[0,1]:[Number(v.success===true),Number(v.success===true)]}
    const low=bounds.B[0]-bounds.A[1],high=bounds.B[1]-bounds.A[0]
    const weight=weighting==='question'?rat(1,rows.length):rat(1,parentIds.length*sizes[row.parent_id])
    return {...row,difference:low===high?low:null,low,high,weight:str(weight),contribution:low===high?str(mul(weight,rat(low))):null}
  })
  const conditions={};for(const c of ['A','B']){const n=counts[c],low=rat(n.success,n.planned),high=rat(n.success+n.not_run,n.planned);conditions[c]={...n,task_success:n.not_run?null:str(low),task_success_bounds:[str(low),str(high)],completion_fraction:str(rat(n.complete,n.planned)),success_given_complete:n.complete?str(rat(n.success,n.complete)):null}}
  const aggregate=(selected,weight)=>selected.reduce((acc,row)=>[add(acc[0],mul(weight(row),rat(row.low))),add(acc[1],mul(weight(row),rat(row.high)))],[rat(0),rat(0)])
  const questionBounds=aggregate(cells,()=>rat(1,rows.length)),parentBounds=aggregate(cells,r=>rat(1,parentIds.length*sizes[r.parent_id]))
  const known=cells.every(r=>r.difference!==null),selectedBounds=weighting==='question'?questionBounds:parentBounds
  const parents=parentIds.map(id=>{const group=cells.filter(r=>r.parent_id===id),bounds=aggregate(group,()=>rat(1,group.length));return {id,questions:group.length,total_weight:str(weighting==='question'?rat(group.length,rows.length):rat(1,parentIds.length)),difference:group.every(r=>r.difference!==null)?str(bounds[0]):null,bounds:bounds.map(str)}})
  return {origin:input.origin,model_execution:false,weighting,q6,rows:cells,parents,conditions,question_weighted_difference:known?str(questionBounds[0]):null,equal_parent_difference:known?str(parentBounds[0]):null,difference:known?str(selectedBounds[0]):null,bounds:selectedBounds.map(str),difference_bounds:questionBounds.map(str),parent_bounds:parentBounds.map(str)}
}

// The editable table is a different fixture: all 16 cells are completed outcomes.
export function compareBinary(input, A, B){
  for(const bits of [A,B]) need(typeof bits==='string' && /^[01]{8}$/.test(bits),'expected_eight_bits')
  const cases=input.cases.map(({question_id,parent_id},i)=>{
    need(question_id==='Q'+(i+1) && parent_id===['P1','P1','P2','P2','P3','P3','P3','P3'][i],'unexpected_layout')
    return {question_id,parent_id,A:{state:'complete',success:A[i]==='1'},B:{state:'complete',success:B[i]==='1'}}
  })
  const result=researchExample({...input,cases})
  const u=result.rows.slice(0,4).reduce((n,r)=>n+r.difference,0)
  const v=result.rows.slice(4).reduce((n,r)=>n+r.difference,0)
  return {A,B,u,v,rows:result.rows,parents:result.parents,
    question:result.question_weighted_difference,parent:result.equal_parent_difference,
    reversed:(u+v)*(2*u+v)<0}
}
