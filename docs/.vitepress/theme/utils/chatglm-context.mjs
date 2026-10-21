// Original release accounting UI. Input facts are copied from Lab128, not fetched or executed.
import example from '../data/chatglm-context-case.json' with {type:'json'}
export const RELEASES=example.releases
export const BUDGET_CASES=example.budget_cases
export const LABELS={'chatglm-6b':'ChatGLM-6B','chatglm2-6b':'ChatGLM2-6B','chatglm3-6b':'ChatGLM3-6B 默认','glm-4-9b':'GLM-4-9B Base','glm-4-9b-chat':'GLM-4-9B-Chat','glm-4-9b-chat-1m':'GLM-4-9B-Chat-1M','glm-4v-9b':'GLM-4V-9B 语言部分'}
function release(id){const row=RELEASES.find(r=>r.id===id);if(!row)throw new RangeError('unknown release');return row}
export function cacheAccount(id,length='common',batch=1){
  const row=release(id)
  if(!['common','half','full'].includes(length)||![1,2].includes(batch))throw new RangeError('invalid comparison condition')
  const tokens=length==='full'?row.sequence_length:length==='half'?1024:2048
  const perGroup=2*row.layers*batch*tokens*row.head_dim*row.bytes_per_element
  return {id,tokens,batch,layers:row.layers,queryHeads:row.query_heads,groups:row.kv_heads,headDim:row.head_dim,
    compactBytes:perGroup*row.kv_heads,perQueryBytes:perGroup*row.query_heads,factor:row.query_heads/row.kv_heads,
    mapping:Array.from({length:row.query_heads},(_,i)=>Math.floor(i/(row.query_heads/row.kv_heads)))}
}
function tokenCount(value){
  if(typeof value!=='string'||!/^\d+$/.test(value)||value.length>9)return null
  const n=Number(value);return Number.isSafeInteger(n)&&n<=2**24?n:null
}
export function budgetAccount(id,prompt,output){
  const row=release(id),p=tokenCount(prompt),g=tokenCount(output)
  if(p===null||g===null)return {valid:false,error:'请填写0至16777216之间的完整非负整数；空白、小数和负数都不参与计算。'}
  if(!row.tokenizer_max_length_text)throw new RangeError('tokenizer declaration is unavailable')
  // A string sentinel can exceed safe JS integers. Only compare the finite chosen releases here.
  if(!['glm-4-9b-chat','glm-4-9b-chat-1m'].includes(id))throw new RangeError('unsupported budget release')
  const tokenizerLimit=Number(row.tokenizer_max_length_text),modelLimit=row.sequence_length,guard=Math.min(tokenizerLimit,modelLimit),total=p+g
  return {valid:true,id,prompt:p,output:g,total,modelLimit,tokenizerLimit,guard,modelFits:total<=modelLimit,guardFits:total<=guard,
    modelRemaining:modelLimit-total,guardRemaining:guard-total}
}
export function gib(bytes){return Number((bytes/2**30).toPrecision(7)).toString()}
export function integerText(n){return n.toLocaleString('en-US')}
