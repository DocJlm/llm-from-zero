// Original deterministic teaching examples. No model execution in this module.
const require=(ok,message)=>{if(!ok)throw new RangeError(message)}
export const SHAPES=Object.freeze({
 lab:{name:'Lab146：四层教学模型',layers:4,h:64,q:4,kv:2,d:16},
 d05:{name:'七月 Dense 0.5B',layers:24,h:1024,q:16,kv:8,d:128},
 d18:{name:'七月 Dense 1.8B',layers:32,h:2048,q:16,kv:4,d:128},
 d4:{name:'七月 Dense 4B',layers:36,h:3072,q:32,kv:8,d:128},
 d7:{name:'七月 Dense 7B',layers:32,h:4096,q:32,kv:8,d:128},
 a13:{name:'A13B',layers:32,h:4096,q:32,kv:8,d:128}
})
export const LENGTHS=Object.freeze([256,32768,262144])
export function headGeometry(input={}){
 const c={preset:'d05',tokens:262144,batch:1,bytes:2,...input},p=SHAPES[c.preset]
 require(p&&LENGTHS.includes(c.tokens)&&[1,2].includes(c.batch)&&[2,4].includes(c.bytes),'Unsupported geometry')
 const naiveD=p.h/p.q,unit=2*c.batch*c.tokens*p.layers*p.kv*c.bytes
 return {...p,qWidth:p.q*p.d,kvWidth:p.kv*p.d,naiveD,naiveQWidth:p.h,cacheBytes:unit*p.d,naiveBytes:unit*naiveD,ratio:p.d/naiveD}
}
export const CASES=Object.freeze({valid:'完整正确答案',wrong:'闭合但答案错误',cut:'答案中途截断',noeos:'少一个 EOS',nested:'答案里嵌套标记',trailing:'EOS 后还有内容',empty:'没有生成任何词元'})
export const MARKERS=Object.freeze(['PAD','BOS','EOS','USER','ASSISTANT','FAST','TRACE','THINK_OPEN','THINK_CLOSE','ANSWER_OPEN','ANSWER_CLOSE'])
const bytes=s=>Array.from(new TextEncoder().encode(s),v=>v+11)
export function protocolExample(input={}){
 const c={mode:'fast',prefill:'fast-empty',scenario:'valid',...input}
 require(['fast','trace'].includes(c.mode)&&['none','fast-empty'].includes(c.prefill)&&Object.hasOwn(CASES,c.scenario),'Unsupported protocol example')
 const prompt='x=2; y=7. What is x+y? Quoted example: <answer>999</answer>.'
 const certificate='x=2;y=7;answer=9',answer=c.scenario==='wrong'?'8':'9'
 let target=[7,...(c.mode==='trace'?bytes(certificate):[]),8,9,...bytes(answer),10,2]
 if(c.scenario==='cut')target=target.slice(0,-2)
 if(c.scenario==='noeos')target=target.slice(0,-1)
 if(c.scenario==='nested')target.splice(target.length-2,0,9)
 if(c.scenario==='trailing')target.push(...bytes('!'))
 const trusted=c.mode==='fast'&&c.prefill==='fast-empty'?[7,8]:[]
 const generated=c.scenario==='empty'?[]:target.slice(trusted.length)
 return {mode:c.mode,prompt,promptIds:bytes(prompt),trusted,generated,expected:'9',certificate}
}
export function parseProtocol(tokens,mode,trusted=[]){
 require(Array.isArray(tokens)&&['fast','trace'].includes(mode),'Invalid parser input')
 require(Array.isArray(trusted)&&(trusted.length===0||(mode==='fast'&&trusted.length===2&&trusted[0]===7&&trusted[1]===8)),'Untrusted prefix')
 let phase='think_open',error=null,trace=[],answer=[]
 for(const t of [...trusted,...tokens]){
  if(error)continue
  if(!Number.isInteger(t)||t<0||t>266){error='invalid_token_id';continue}
  if(phase==='done'){error='trailing_after_eos';continue}
  if(phase==='think_open'){if(t===7)phase='think';else error='expected_think_open'}
  else if(phase==='think'){if(t===8)phase='answer_open';else if(t>=11)trace.push(t);else error='unexpected_marker_in_trace'}
  else if(phase==='answer_open'){if(t===9)phase='answer';else error='expected_answer_open'}
  else if(phase==='answer'){if(t===10)phase='eos';else if(t>=11)answer.push(t);else error='unexpected_marker_in_answer'}
  else if(phase==='eos'){if(t===2)phase='done';else error='expected_eos'}
 }
 const state={phase,trace_ids:trace,answer_ids:answer,error,consumed:trusted.length+tokens.length}
 if(error)return {...state,result:{parseable:false,error}}
 if(phase!=='done')return {...state,result:{parseable:false,error:'incomplete_'+phase}}
 let a,t
 try{a=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(Uint8Array.from(answer,x=>x-11));t=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(Uint8Array.from(trace,x=>x-11))}catch{return {...state,result:{parseable:false,error:'invalid_utf8'}}}
 if(!(a==='NA'||(/^(?:0|-?[1-9][0-9]{0,4})(?![\s\S])/.test(a)&&Math.abs(Number(a))<=10000)))return {...state,result:{parseable:false,error:'noncanonical_answer'}}
 if(mode==='fast'&&t)return {...state,result:{parseable:false,error:'nonempty_fast_trace'}}
 if(mode==='trace'&&!t)return {...state,result:{parseable:false,error:'empty_trace'}}
 return {...state,result:{parseable:true,answer:a,certificate:t,mode}}
}
export const PHASES=Object.freeze({think_open:'等待演算起始',think:'读取演算文字',answer_open:'等待答案起始',answer:'读取答案文字',eos:'等待 EOS',done:'结构已闭合'})
export function tokenLabel(id){require(Number.isInteger(id)&&id>=0&&id<267,'Token ID');return id<11?MARKERS[id]:String.fromCharCode(id-11)}
