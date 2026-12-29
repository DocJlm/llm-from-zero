export const labels=['决策开始','工具尝试','真正执行','工具返回','接纳观察','重试','重放','连续无进展','逻辑毫秒']

export function frame(row, index) {
  if (!Number.isInteger(index) || index<0 || index>=row.steps.length) throw new RangeError('事件超出记录')
  const current=row.steps[index]
  const previous=index?row.steps[index-1].counts:labels.map(()=>0)
  const counts=current.counts
  if (counts.length!==labels.length || !counts.every(v=>Number.isInteger(v)&&v>=0) ||
      !(counts[4]<=counts[3] && counts[3]<=counts[2] && counts[2]<=counts[1] && counts[1]<=counts[0])) {
    throw new RangeError('本组计数不一致')
  }
  const differences=counts.map((v,i)=>v-previous[i])
  if (differences.some((v,i)=>v<0 && i!==7)) throw new RangeError('累计数不能回退')
  const end=!row.steps[index+1]?.processed
  return { current, counts, differences, end }
}

export function meaning(step) {
  if (!step.processed) return '只保留了原始事件。它没有开始新决策，不能增加调用次数。'
  switch (step.code) {
    case 'tool_failed': return '已预留尝试，故障发生在工具体执行之前。'
    case 'execution_unknown': return step.reason==='call_deadline'
      ? '工具体已经返回，结果超过本次调用时限，应用没有接纳。'
      : '后台游标从 0 到 1，回包丢失。应用不能把后台记录当作自己已经看到的资料。'
    case 'replayed': return '同一调用号重放了失败记录。没有再进入工具体。'
    case 'record': return step.progress ? '原文已接纳，这次带来了新资料。' : '读取成功，但同一条原文已经在手里了。'
    case 'found': return '找到了下一条线索，还要读取原文才能引用。'
    case 'end': return '查询已到底，后面没有更多记录。'
    case 'admission_rejected': return '未获准使用这个工具。消耗一次决策，没有发出调用。'
    case 'logical_deadline': return '决策已经开始，返回时越过时限，未发出工具调用。'
    case 'tool_budget': return '六次尝试已经用尽。提议被记录，工具没有再启动。'
    case 'final_submitted': return '进入内容评阅。引文能定位，仍需核对它是否支持答案。'
    default: throw new RangeError('当前练习没有这类事件')
  }
}
