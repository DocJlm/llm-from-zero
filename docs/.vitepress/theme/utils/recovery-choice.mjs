export const actions = {
  admit:'重新核原提议', dispatch:'发送已保存的意图', query:'先查原回执',
  finish:'继续检查最终答案', return:'返回原终态', stop:'保留未知并停止'
}
export const phases = {
  ready:'尚无准入的意图', prepared:'已记下意图，尚未预留派发', dispatched:'已预留派发，尚未接纳回执',
  accepted:'已接纳回执', terminal:'已提交最终状态'
}
export const boundaries = {
  before_intent_commit:'意图还没有提交', after_intent_commit:'意图刚提交',
  after_dispatch_reserve:'已预留派发，还没进入工具', before_tool_commit:'进了工具，事务还没提交',
  after_tool_commit:'工具已经提交，应用还没收到确认', after_tool_return:'应用收到回包，还没开始接纳事务',
  before_accept_commit:'接纳事务还没有提交', after_accept_commit:'接纳已经提交，缓存还没更新',
  after_checkpoint:'缓存已更新，还没处理最终答案', after_final_commit:'最终状态已经提交，确认还没发出'
}
// Only the lab's verified application state and tool contract are available before a query.
export function choose({phase,profile}) {
  if (!['receipted','opaque'].includes(profile)) throw new RangeError('未识别的工具合同')
  switch(phase) {
    case 'ready': return 'admit'
    case 'prepared': return 'dispatch'
    case 'dispatched': return profile==='receipted'?'query':'stop'
    case 'accepted': return 'finish'
    case 'terminal': return 'return'
    default: throw new RangeError('未识别的阶段')
  }
}
export function explain(row) {
  if (row.outcome==='dispatch_budget') return '查询确认没有回执，但第一次预留已经用完派发额度，没有再次发送。'
  if (row.outcome==='execution_unknown') return row.profile==='opaque'
    ? '工具没有持久回执。应用不能确认结果，停止后没有补发。'
    : '应用预留了查询额度，回执服务却不可用。应用没有写入成功结论，也没有补发。'
  switch (choose(row)) {
    case 'admit': return '未提交的意图没有生效。重新核对原提议后，才记录意图并派发。'
    case 'dispatch': return '已有有效意图，还没有派发记录。继续原操作，预留第一次派发。'
    case 'query': return row.tail.includes('receipt_absent')
      ? '查到可靠的无回执结果，且还有额度。保持同一个操作号和参数，另扣一次派发。'
      : '工具返回已提交的匹配回执。应用接纳一次，不再派发。'
    case 'finish': return '应用已经接纳回执。继续核对最终答案，无需查询或再写一次。'
    case 'return': return '最后一次确认丢失，已提交的终态仍然有效。重核后直接返回。'
    default: throw new RangeError('记录与合同不匹配')
  }
}
