export const policyNames={atomic:'只取命中段',adjacent:'取同文档相邻段'}
export const statusNames={retained:'整组保留',budget_exceeded:'超限，整组停止',after_budget_cut:'已停止，不再考虑',duplicate:'全部重复，无需再放'}
export const taskNames={accepted:'机械通过',failed:'失败',not_attempted:'未尝试',rank_busy:'正在运行'}
export function selectionView(data,id,policy,step=6){
  const question=data.questions.find(q=>q.question_id===id)
  if(!question||!Object.hasOwn(policyNames,policy)||!Number.isInteger(step)||step<0||step>6)throw new Error('invalid evidence view')
  const saved=question.policies[policy],decisions=saved.decisions.slice(0,step)
  const retained=decisions.filter(d=>d.status==='retained').flatMap(d=>d.fresh)
  if(new Set(retained).size!==retained.length)throw new Error('duplicated retained paragraph')
  const bytes=retained.reduce((n,id)=>n+new TextEncoder().encode(data.paragraphs[id]).length,0)
  const required=saved.metric.required_ids,covered=required.filter(id=>retained.includes(id))
  return {question,saved,step,decisions,retained,bytes,required,covered,
    allRequired:required.length?covered.length===required.length:null,
    current:step?saved.decisions[step-1]:null,final:step===6}
}
export function stateView(data,profile='all',state='all',jobId=null){
  const profiles=new Set(data.states.map(r=>r.profile))
  if(profile!=='all'&&!profiles.has(profile))throw new Error('invalid profile')
  if(state!=='all'&&!Object.hasOwn(taskNames,state))throw new Error('invalid state')
  const rows=data.states.filter(r=>(profile==='all'||r.profile===profile)&&(state==='all'||r.state===state))
  const selected=rows.find(r=>r.job_id===jobId)??rows[0]??null
  const counts=Object.fromEntries(Object.keys(taskNames).map(k=>[k,data.states.filter(r=>r.state===k).length]))
  return {rows,selected,counts,expected:data.states.length,attempted:data.states.filter(r=>r.attempts.length).length,
    launches:data.states.reduce((n,r)=>n+r.attempts.filter(a=>a.actual_launch_recorded).length,0),modelQuality:null}
}
