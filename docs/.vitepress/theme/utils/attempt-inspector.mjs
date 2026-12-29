export const titles = {
  'receipt-duplicate-key':'同名字段','receipt-malformed-json':'格式不全','receipt-nonfinite':'非有限数',
  'receipt-two-objects':'两个对象','receipt-invalid-utf8':'错误编码','receipt-extra-command':'多余字段',
  'receipt-too-many-claims':'主张过多','receipt-bad-quote':'找不到引文','receipt-missing-evidence':'缺资料编号',
  'receipt-supported':'原意相符','receipt-contradicted':'原意相反','receipt-insufficient':'资料不足',recompute:'重新摘录'
}
export const layers={ backend:'来源和完整性',parse:'字节和解析',schema:'结构和字段',binding:'身份绑定',citations:'引用位置',current_sources:'当前资料' }
export const states={passed:'通过',rejected:'拒绝',not_run:'未执行'}
export function inspect(row){
  if(row.layers.length!==Object.keys(layers).length) throw new RangeError('检查记录不全')
  let first=null
  for(const [i,[key,state,code]] of row.layers.entries()){
    if(key!==Object.keys(layers)[i]||!Object.hasOwn(states,state)) throw new RangeError('层次不匹配')
    if((state==='not_run')!==!!first) throw new RangeError('停止位置不一致')
    if(state==='rejected') first={key,code}
  }
  if(row.draft!==!first || (first && first.code!==row.stop)) throw new RangeError('草稿与机械检查不一致')
  return first
}
export const contrast = {
  quote:'保存回执丢失时，先用原来的操作ID查询结果。',
  'receipt-supported':'未收到保存提示时，应先用原操作ID查询结果。',
  'receipt-contradicted':'没有提示就证明数据库没有提交，应立即换新操作ID保存。'
}
