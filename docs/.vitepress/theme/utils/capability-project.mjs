export const outcomeNames={not_ended:'未正常结束',encoding_error:'编码错误',format_error:'格式错误',unnecessary_refusal:'错误拒答',unsupported_answer:'无依据作答',wrong_value:'数值错误',correct:'正确'}
export const cellNames={kept:'保留正确',lost:'丢失原正确',gained:'新增正确',neither:'前后均错'}
const need=(condition,message)=>{if(!condition)throw new RangeError(message)}
export function outcomeView(data,model='full-17081',split='validation'){
  need(data.model_order.includes(model),'unknown_model')
  need(['validation','confirmation'].includes(split),'unknown_split')
  return structuredClone({model,split,newBase:data.models.base[`cpu-new-${split}`],newResult:data.models[model][`cpu-new-${split}`],
    oldBase:data.models.base[`cpu-old-${split}`],oldResult:data.models[model][`cpu-old-${split}`]})
}
export function retentionView(data,model='lora-17081',split='train',task='copy',cell='kept',id=null){
  need(data.model_order.includes(model)&&model!=='base','unknown_adapted_model')
  need(['train','validation','confirmation'].includes(split),'unknown_split')
  need(['lookup','copy'].includes(task),'unknown_task');need(Object.hasOwn(cellNames,cell),'unknown_cell')
  const role=`cpu-old-${split}`,pair=data.pairs[model][role][task],ids=pair.ids[cell]
  if(id!==null)need(ids.includes(id),'row_outside_cell')
  const selected=id??ids[0]??null
  const pick=m=>data.old_records[m][role].find(r=>r.id===selected)
  return structuredClone({model,split,task,cell,ids,pair:pair.summary,selected,
    question:selected===null?null:data.questions[selected],before:selected===null?null:pick('base'),
    after:selected===null?null:pick(model)})
}
export function retentionText(value){
  need(value===null||(typeof value==='number'&&Number.isFinite(value)&&value>=0&&value<=1),'invalid_retention')
  return value===null?'不适用：基座正确数为0':`${(value*100).toFixed(1)}%`
}
export function answerText(row){
  if(row.text!==null)return row.text
  if(row.raw_hex!==null)return `无法显示为原始UTF-8文字；原字节HEX：${row.raw_hex}`
  return `含非法协议编号，无法拼接完整原字节；完整ID：${row.sampled_ids.join(', ')}`
}
