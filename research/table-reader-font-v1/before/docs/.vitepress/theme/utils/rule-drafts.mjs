// Original teaching calculators. No model, API, random generator or hidden answer.
export const EVENTS=Object.freeze([
 {id:1,kind:'set',key:'D0.F',a:1,b:1,text:'e1：D0.F = x + 1'},
 {id:2,kind:'set',key:'D1.F',a:2,b:0,text:'e2：D1.F = 2x'},
 {id:3,kind:'set',key:'D0.F',a:1,b:-2,text:'e3：D0.F = x − 2'},
 {id:4,kind:'revoke',old:3,text:'e4：撤销 e3'},
 {id:5,kind:'set',key:'D0.G',a:-1,b:4,text:'e5：D0.G = −x + 4'},
 {id:6,kind:'revoke',old:1,text:'e6：撤销 e1'},
].map(Object.freeze))
export const KEYS=['D0.F','D0.G','D1.F','D1.G']
export const MODES={direct:'只给答案',brief:'列依赖证书',audit:'列完整核对'}
const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k)
const require=(v,m)=>{if(!v)throw new RangeError(m)}
export function ruleRevision({cut=4,x=3,key='F',scope='D0',mode='brief'}={}){
 require(Number.isInteger(cut)&&cut>=1&&cut<=6,'cut');require([-2,0,3].includes(x),'x');require(['F','G'].includes(key),'key');require(['D0','D1','pair'].includes(scope),'scope');require(own(MODES,mode),'mode')
 const stacks=Object.fromEntries(KEYS.map(k=>[k,[]])),revoked=[],revokes=[]
 for(const e of EVENTS.slice(0,cut)){if(e.kind==='set')stacks[e.key].push(e);else{revoked.push(e.old);revokes.push(`e${e.id}>e${e.old}`);for(const k of KEYS)stacks[k]=stacks[k].filter(v=>v.id!==e.old)}}
 const active=Object.fromEntries(KEYS.map(k=>[k,stacks[k].at(-1)||null])),selected=scope==='pair'?[`D0.${key}`,`D1.${key}`]:[`${scope}.${key}`]
 const rows=selected.map(k=>{const e=active[k];return {key:k,event:e?.id??null,a:e?.a??null,b:e?.b??null,value:e?e.a*x+e.b:null}}),answer=rows.map(r=>r.value===null?'NA':String(r.value)).join(','),used=[...new Set(rows.flatMap(r=>r.event===null?[]:[r.event]))].sort((a,b)=>a-b)
 const certificate=mode==='direct'?'':mode==='brief'?'U='+(used.map(i=>'e'+i).join(',')||'-'):'S='+KEYS.map(k=>k+':'+(active[k]?'e'+active[k].id:'-')).join(',')+';R='+(revokes.join(',')||'-')
 const encode=s=>Array.from(new TextEncoder().encode(s),b=>b+1),tokens=[260,...encode(certificate),261,...encode(answer),262]
 return {rows,answer,certificate,tokens,active:Object.fromEntries(KEYS.map(k=>[k,active[k]?.id??null])),revoked,events:EVENTS.map(e=>({id:e.id,status:e.id>cut?'future':e.kind==='revoke'?'revoke':revoked.includes(e.id)?'revoked':active[e.key]?.id===e.id?'active':'shadowed'}))}
}
export const SCENARIOS={first:'第一份候选易被拒绝',second:'第二份候选易被拒绝',all:'两份候选都符合目标',eos:'候选就是结束标记'}
export const TOKENS=['A','B','EOS']
const select=(ps,u)=>{let s=0;for(let i=0;i<ps.length;i++){s+=ps[i];if(u<s)return TOKENS[i]}throw new RangeError('probability support')}
export function draftVerification({scenario='first',depth=2,budget=4,u=.8}={}){
 require(own(SCENARIOS,scenario),'scenario');require([1,2].includes(depth),'depth');require([2,3,4].includes(budget),'budget');require([.1,.8].includes(u),'u')
 const proposed=(scenario==='eos'?['EOS']:['B','A']).slice(0,Math.min(depth,budget-1)),emitted=['X'],checks=[];let accepted=0,extra=null,reason=null
 for(let i=0;i<proposed.length;i++){
  const p=scenario==='eos'?[.2,.2,.6]:scenario==='first'&&i===0?[.6,.1,.3]:scenario==='second'&&i===1?[.1,.6,.3]:[.4,.4,.2]
  const q=scenario==='eos'?[.2,.2,.6]:scenario==='first'&&i===0?[.2,.6,.2]:scenario==='second'&&i===1?[.6,.2,.2]:[.4,.4,.2]
  const t=proposed[i],j=TOKENS.indexOf(t),ratio=Math.min(1,p[j]/q[j]),ok=u<ratio
  const positive=p.map((v,j)=>Math.max(v-q[j],0)),sum=positive.reduce((a,b)=>a+b,0),residual=sum?positive.map(v=>v/sum):null
  checks.push({index:i+1,token:t,p,q,acceptProbability:ratio,u,accepted:ok,residual})
  if(ok){accepted++;emitted.push(t);if(t==='EOS'){reason='accepted_eos';break}}
  else{extra=select(residual,.25);reason='rejected';break}
 }
 if(reason===null&&emitted.length<budget){extra=select([.25,.5,.25],.25);reason='bonus'}
 if(reason===null)reason='budget'
 const retained=['历史','X',...proposed.slice(0,accepted)],discarded=proposed.slice(accepted)
 if(extra!==null)emitted.push(extra)
 return {anchor:'X',proposed,checks,accepted,extra,reason,emitted,verificationCache:['历史','X',...proposed],retainedCache:retained,discarded,finalCache:['历史',...emitted],mtpRefresh:emitted.filter(t=>t!=='EOS'),targetVerifyCalls:1}
}
export function draftStage(input={},stage=0){
 require(Number.isInteger(stage)&&stage>=0&&stage<=2,'stage');const r=draftVerification(input)
 return {...r,stage,visibleCommitted:stage<2?[]:r.emitted,targetCache:stage===0?['历史']:stage===1?r.verificationCache:r.finalCache,proposalInputs:['X',...r.proposed.slice(0,-1)]}
}
