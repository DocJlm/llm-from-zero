export const edits={
  original:['原句和四项数值','最后一项用两种取法的完整题比例相减，分母都是 18。末尾几位受浮点表示影响，程序允许 1e-9 的绝对差。'],
  original_shorter_list:['原句只查百分点差','这里只有一项，和 C06 的第四项一样。材料覆盖的变化不能代替自然课堂里的模型回答质量。'],
  broader_claim:['只扩大中文结论','四项检查仍查同一批材料。新增推论涉及自然课堂和模型回答，程序没有评判这部分。'],
  wrong_text_number:['只改中文里的数字','正文数字变了。程序仍比较清单里的合并分区差值，根本没有读取这串中文里的数字。'],
  wrong_probe:['只改最后一项的期望值','以 18 题为分母，差值是 100/9 个百分点。16.67 附近的数来自另一批题。'],
  different_split:['最后一项改用确认分区','最后一项用的是 9/12 和 11/12，前三项仍来自合并的 18 题。每项单独相符也可能拼成一份分区混杂的说明。'],
  probes_removed:['清空检查项','没有数值可比较。空清单得不到数值相符的结论。'],
  zero_as_rate:['原句把空分母写成零','原来答对 0 道题是测量结果。保持率的分母是原正确题数，所以无法计算。'],
  fix_probe_only:['只修正保持率期望值','期望值已改成 null。原句依旧把保持率写成 0，文字还需要改。'],
  fix_text_only:['只修正保持率的中文','中文已经写清无法计算，但检查清单里仍然填了 0。'],
  fix_both:['同时修正文字和检查项','中文说明了分母为什么为空，数值清单也保留 null。程序只核对后者。'],
  unknown_as_zero:['把未测结果填成零','模型质量还没测。把未知写成 0 相当于凭空添加一份测量。'],
  boolean_as_integer:['把布尔值换成整数','记录的是两条流是否相同。整数 1 与布尔值 true 在这份检查约定中类型不同。']
}
export const labels={matched:'数值相符',mismatch:'数值不符',not_checked:'没有检查项'}
export const facts={
  all_atomic_all_required_count:'全部 · 只取命中段的完整题数',
  all_adjacent_all_required_count:'全部 · 带相邻段的完整题数',
  all_atomic_answerable:'全部 · 可回答题数',
  all_evidence_pp:'全部 · 百分点差',
  confirmation_evidence_pp:'确认 · 百分点差',
  conditional_base_correct:'基座原本答对的题数',
  conditional_retention:'原正确题保持率',
  model_results:'模型质量结果',
  removed_exact:'删去的完整副本数',
  arms_identical:'两条训练流相同',
  effect_enabled:'已启用效果比较'
}
export function feedback(record,prediction){
  if(!Object.hasOwn(edits,record.example)||!Object.hasOwn(labels,prediction))throw new Error('unknown choice')
  return {same:record.numeric_status===prediction,status:labels[record.numeric_status],reason:edits[record.example][1]}
}
