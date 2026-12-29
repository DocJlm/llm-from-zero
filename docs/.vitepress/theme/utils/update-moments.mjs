const labels = ['前向与损失', '反向结束', '参数更新后', '清梯度后', '删除输出后']

export function updateMoment(index, trace) {
  if (!Number.isInteger(index) || index < 0 || index >= trace.length) throw new RangeError('请选一个记录时点')
  const { round, phase, entries, gradient, retained, loss } = trace[index]
  const label = index ? '第 ' + round + ' 轮 · ' + labels[(index - 1) % 5] : '初始化'
  const version = index ? round - Number(['forward_and_loss','backward'].includes(phase)) : 0
  return { label, version, entries, gradient,
    shown: retained ? loss.toFixed(6) + '（第 ' + (round - 1) + ' 版）' : '未持有',
    stale: retained && version === round }
}
