export const reasons = Object.freeze({
  ok:'工具执行成功', answer_checks_passed:'自动检查通过，仍需人工复核',
  answer_batch_unsupported:'卡片没有支持这个批大小', answer_evidence_missing:'找不到答复引用的调用',
  answer_numeric_mismatch:'答复中的数值与证据不符', arguments_do_not_match_card:'计算参数与卡片不符',
  arguments_schema_rejected:'参数未通过字段合同', call_deadline_exhausted:'达到单次调用时限',
  call_id_conflict:'同一调用编号下的请求内容不同', card_not_found:'查表时没有找到卡片',
  card_version_not_found:'查表时没有找到这个版本', execution_budget_exhausted:'执行次数用尽',
  injected_adapter_error:'实验在适配层注入异常', missing_card_observation:'尚未取得查卡结果',
  not_processed:'流程已停，只保存原文', proposal_budget_exhausted:'提议次数用尽',
  proposal_parse_rejected:'提议未通过解析检查', result_delivery_lost:'实验模拟返回结果丢失',
  run_deadline_exhausted:'达到总截止时间', task_card_not_allowed:'卡号不在任务范围内',
  task_version_mismatch:'版本与任务不符', tool_not_allowed:'工具不在允许范围内'
})

export function explainEvent(event) {
  if (!Object.hasOwn(reasons,event.code)) throw new RangeError('缺少事件说明')
  if (event.reuse!==null) return '沿用第 '+event.reuse+' 条的结果，没有重新执行'
  return reasons[event.code]
}
