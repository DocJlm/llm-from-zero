// Original teaching fixtures. No model runs, hidden labels or learned weights.
const require=(ok,message)=>{if(!ok)throw new RangeError(message)}
export const INPUTS=Object.freeze([2,-1,3,1])
export const BOUNDARIES=Object.freeze({continue:'继续同一样本',reset:'新的独立样本',padding:'这里是 padding'})
export const RECOVERIES=Object.freeze({both:'两份状态都恢复',ssm:'只恢复摘要 h',counter:'只把位置计数退回'})
function advance(state,x,event){
 if(event==='padding')return {...state}
 const old=event==='reset'?{h:0,q:0}:state
 return {h:.5*old.h+x+.5*old.q,q:x}
}
function walk(initial,start,cut,boundary){
 let state={...initial};const rows=[]
 for(let i=start;i<INPUTS.length;i++){
  const event=i===cut?boundary:'continue',before={...state};state=advance(state,INPUTS[i],event)
  rows.push({position:i+1,x:INPUTS[i],event,before,after:{...state}})
 }
 return {rows,final:state,nextH:advance(state,0,'continue').h}
}
export function stateCarry(input={}){
 const c={initial:0,cut:2,boundary:'continue',recovery:'both',...input}
 require([-2,0,2].includes(c.initial)&&[1,2,3].includes(c.cut)&&Object.hasOwn(BOUNDARIES,c.boundary)&&Object.hasOwn(RECOVERIES,c.recovery),'Unsupported state fixture')
 const reference=walk({h:c.initial,q:0},0,c.cut,c.boundary),snapshot={...reference.rows[c.cut-1].after}
 const restored=c.recovery==='both'?{...snapshot}:c.recovery==='ssm'?{h:snapshot.h,q:0}:{...reference.final}
 const resumed=walk(restored,c.cut,c.cut,c.boundary)
 return {input:c,reference,snapshot,restored,resumed,sameH:reference.final.h===resumed.final.h,sameQ:reference.final.q===resumed.final.q,sameState:reference.final.h===resumed.final.h&&reference.final.q===resumed.final.q,sameNext:reference.nextH===resumed.nextH}
}
export const MARKERS=Object.freeze(['PAD','BOS','EOS','USER','ASSISTANT','SHORT','TRACE','THINK_OPEN','THINK_CLOSE','ANSWER_OPEN','ANSWER_CLOSE'])
export const MODES=Object.freeze({short:'强制 short',trace:'强制 trace',auto:'自主 auto'})
export const CASES=Object.freeze({right:'完整正确片段',wrong:'答案写错',bad_trace:'演算内容出错',mode_position:'模式放错位置',no_eos:'删掉最后的 EOS'})
export const PHASES=Object.freeze({choice:'等待模式选择',think_open:'等待演算起始',think:'读取演算',answer_open:'等待答案起始',answer:'读取答案',eos:'等待 EOS',done:'结构已闭合'})
export const PROMPT='Ledgers\nD0:1,2|A,A,3|T,A,B,2|C,B,9\nD1:0,0|S,B,5|A,A,4\nQ:S,D0'
export const CERTIFICATE='D0:1,2/4,2/2,4/2,9;D1:0,0/0,5/4,5'
const encode=s=>Array.from(new TextEncoder().encode(s),b=>b+11)
export function budgetFixture(input={}){
 const c={mode:'auto',choice:'short',scenario:'right',policy:'equal',maxNew:160,...input}
 require(Object.hasOwn(MODES,c.mode)&&['short','trace'].includes(c.choice)&&Object.hasOwn(CASES,c.scenario)&&['equal','split'].includes(c.policy)&&[8,16,32,160].includes(c.maxNew),'Unsupported budget fixture')
 const chosen=c.mode==='auto'?c.choice:c.mode,answer=c.scenario==='wrong'?'12':'11'
 const trace=c.scenario==='bad_trace'?CERTIFICATE.replace('2,9','2,8'):chosen==='trace'?CERTIFICATE:''
 let tokens=[...(c.mode==='auto'?[chosen==='short'?5:6]:[]),7,...encode(trace),8,9,...encode(answer),10,2]
 if(c.scenario==='mode_position')tokens=c.mode==='auto'?tokens.slice(1):[chosen==='short'?5:6,...tokens]
 if(c.scenario==='no_eos')tokens=tokens.slice(0,-1)
 const short=c.mode==='short'||(c.mode==='auto'&&tokens[0]===5),cap=c.policy==='split'&&short?Math.min(32,c.maxNew):c.maxNew
 return {input:c,prompt:PROMPT,expected:'11',certificate:CERTIFICATE,prefixTokens:3+encode(PROMPT).length+(c.mode==='auto'?0:1),tokens,cap,visible:tokens.slice(0,cap),budgetCut:tokens.length>cap}
}
export function parseAdaptive(tokens,requested){
 require(Array.isArray(tokens)&&Object.hasOwn(MODES,requested),'Parser input')
 let mode=requested==='auto'?null:requested,phase=mode?'think_open':'choice',trace=[],answer=[],error=null
 for(const t of tokens){
  if(error)continue
  if(!Number.isInteger(t)||t<0||t>266){error='invalid_id';continue}
  if(phase==='done'){error='trailing_after_eos';continue}
  if(phase==='choice'){if(t===5||t===6){mode=t===5?'short':'trace';phase='think_open'}else error='missing_structural_choice'}
  else if(phase==='think_open'){if(t===7)phase='think';else error='expected_think_open'}
  else if(phase==='think'){if(t===8)phase='answer_open';else if(t>=11)trace.push(t);else error='marker_in_trace'}
  else if(phase==='answer_open'){if(t===9)phase='answer';else error='expected_answer_open'}
  else if(phase==='answer'){if(t===10)phase='eos';else if(t>=11)answer.push(t);else error='marker_in_answer'}
  else if(phase==='eos'){if(t===2)phase='done';else error='expected_eos'}
 }
 const state={requested,mode,phase,trace_ids:trace,answer_ids:answer,error,consumed:tokens.length}
 if(error)return {...state,result:{parseable:false,error}}
 if(phase!=='done')return {...state,result:{parseable:false,error:'incomplete_'+phase}}
 let a,t
 try{const decoder=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true});a=decoder.decode(Uint8Array.from(answer,x=>x-11));t=decoder.decode(Uint8Array.from(trace,x=>x-11))}catch{return {...state,result:{parseable:false,error:'invalid_utf8'}}}
 const canonical=/^(?:0|-?[1-9][0-9]{0,2})(?:,(?:0|-?[1-9][0-9]{0,2}))?(?![\s\S])/.test(a)&&a.split(',').every(x=>Math.abs(Number(x))<=100)
 if(!(a==='NA'||canonical))return {...state,result:{parseable:false,error:'noncanonical_answer'}}
 if(mode==='short'&&t)return {...state,result:{parseable:false,error:'nonempty_short_trace'}}
 if(mode==='trace'&&!t)return {...state,result:{parseable:false,error:'empty_trace'}}
 return {...state,result:{parseable:true,requested_mode:requested,mode,answer:a,certificate:t}}
}
export function budgetResult(input={},count){
 const fixture=budgetFixture(input);require(Number.isInteger(count)&&count>=0&&count<=fixture.visible.length,'Delivered token count')
 const parsed=parseAdaptive(fixture.visible.slice(0,count),fixture.input.mode)
 return {fixture,parsed,correct:parsed.result.parseable&&parsed.result.answer===fixture.expected,certificateValid:parsed.mode==='trace'?Boolean(parsed.result.parseable&&parsed.result.certificate===fixture.certificate):null,denominator:1,usedTokens:count}
}
export function tokenLabel(id){require(Number.isInteger(id)&&id>=0&&id<267,'Token ID');return id<11?MARKERS[id]:String.fromCharCode(id-11)}
