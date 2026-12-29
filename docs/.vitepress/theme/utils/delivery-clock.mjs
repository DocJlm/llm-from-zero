// Times are authored offsets, in seconds. No timers, transport or model.
export const starts = Object.freeze(['确认未发', '可能已发', '响应损坏', '等待时取消', '能力不符'])
export const endings = Object.freeze(['按时通过', '算错了', '长度用尽', '8 秒取消', '同时取消', '10 秒取消', '正好 12 秒', '迟到 1 秒'])

export function replayDelivery(start, ending) {
  if (![start,ending].every(Number.isInteger) || !starts[start] || !endings[ending]) {
    throw new RangeError('请选用题中提供的条件')
  }
  const rows = []
  let state = '进行中'
  let decided = null
  let attempt = 1
  let protocol = '未收到'
  let content = '未检查'
  function observe(t, event, { cancel=false, failed=false, checked=false }={}) {
    if (decided === null) {
      if (cancel) state = '已取消'
      else if (t >= 12) state = '已超时'
      else if (failed) state = '未通过'
      else if (checked) state = protocol==='正常结束' && content==='通过' ? '已交付' : '未通过'
      if (state !== '进行中') decided = t
    }
    rows.push({ t, event, attempt, protocol, content, state, decided, left:Math.max(0,12-t) })
  }
  if (start === 4) {
    attempt = 0
    observe(0,'适配器不支持题目要求的字段。没有调用服务。',{failed:true})
    return rows
  }
  observe(0,'接纳任务，分配第一次尝试的请求编号。')
  protocol = '客户端出错'
  if (start===1 || start===2) {
    observe(2,start===1 ? '写入后断线，远端结果未知，停止自动重发。' : '已收 HTTP 200，响应无法解析，不能推断题目答错。',{failed:true})
    return rows
  }
  observe(2,'连接失败，确认没有发送。等 1 秒后再决定。')
  if (start===3) {
    observe(3,'准备重试时先看到了取消，保留第一次的错误。',{cancel:true})
    return rows
  }
  attempt = 2
  protocol = '未收到'
  observe(3,'还有 9 秒。换一个请求编号，本次阻塞的等待目标是 4 秒。')
  protocol = '收到响应头'
  observe(5,'HTTP 200 到达。还没有可检查的答案。')
  protocol = '部分文字'
  observe(7,'读到“导数为 2w”。只显示已收到的部分。')
  if (ending===3) observe(8,'处理取消，保留半句话。远端是否停止仍未知。',{cancel:true})
  protocol = ending===2 ? '长度终止' : '正常结束'
  observe(9,ending===2 ? '收到 length 和结束标记。' : '收到 stop 和结束标记。')
  content = ending===1 ? '不通过' : '通过'
  const t = ending===6 ? 12 : ending===7 ? 13 : 9.5
  observe(t,[
    '三项都对，赶在截止前交付。',
    '误称 1.6 是最低点，第三项没有通过。',
    '三项都对，本例仍单独处理长度终止。',
    '补记迟到的检查结果，保留第 8 秒的取消决定。',
    '这一轮同时看到通过和取消，先处理取消。',
    '三项都对，已作出交付决定。',
    '检查完成时刚好用满 12 秒，已无余量。',
    '第 13 秒才拿到检查结果，按实际时刻记超时。'
  ][ending],{checked:true,cancel:ending===4})
  if (ending===5) observe(10,'此时才处理取消。先前的交付决定不再改写。',{cancel:true})
  return rows
}
