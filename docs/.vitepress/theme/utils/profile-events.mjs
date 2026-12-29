export function profileEvent(trace, shape, id) {
  const rows = trace[shape]
  if (!['T4','T8'].includes(shape) || !Array.isArray(rows)) throw new RangeError('请选择输入长度')
  const event = rows.find(row => row.id === id)
  if (!event) throw new RangeError('所选记录里没有这个事件')
  const group = rows.filter(row => row.left.join() === event.left.join() && row.right.join() === event.right.join())
  return {
    ...event,
    group,
    forward: group.filter(r => r.stage === 'forward').length,
    backward: group.filter(r => r.stage === 'backward').length
  }
}
