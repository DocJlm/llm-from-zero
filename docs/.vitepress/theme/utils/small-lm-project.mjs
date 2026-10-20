const need=(ok,message)=>{if(!ok)throw Error(message)}
export function materialRecord(data,id='author'){
  const item=data.materials.find(x=>x.id===id)
  need(item,'unknown_material')
  return structuredClone(item)
}
export function generationRecord(data,{condition='retain',prompt='empty',step=1}={}){
  const item=data.samples.find(x=>x.condition===condition&&x.id===prompt)
  need(item,'unknown_generation_sample')
  need(Number.isInteger(step)&&step>=1&&step<=item.trace.length,'step_out_of_range')
  const sample=structuredClone(item),current=sample.trace[step-1]
  const bytes=sample.raw_hex.match(/.{2}/g)?.map(x=>Number.parseInt(x,16))??[]
  const error=sample.utf8.decode_error
  return {sample,current,step,totalSteps:sample.trace.length,
    fullOutput:bytes.map((value,index)=>({index,value,hex:value.toString(16).padStart(2,'0'),
      firstError:error!==null&&index>=error.start&&index<error.end}))}
}
export function tokenLabel(id){
  need(Number.isInteger(id)&&id>=0&&id<=258,'invalid_token_id')
  return id===256?'BOS':id===257?'EOS':id===258?'PAD':String(id)
}
export function tokenHex(id){
  need(Number.isInteger(id)&&id>=0&&id<=258,'invalid_token_id')
  return id<256?id.toString(16).padStart(2,'0').toUpperCase():'特殊编号'
}
export function probabilityText(value){
  need(Number.isFinite(value)&&value>=0&&value<=1,'invalid_probability')
  return value.toFixed(8)
}
