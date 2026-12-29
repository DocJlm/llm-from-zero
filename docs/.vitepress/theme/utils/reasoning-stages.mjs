// Table 3 of DeepSeek-R1 v2. Integers in tenths of a percentage point.
export const stages = [
  { name: 'Zero', from: 'V3-Base', signal: '准确性和格式奖励', scores: [779,758,466,247] },
  { name: 'Dev1', from: 'V3-Base', signal: '筛选整理的冷启动示范', scores: [590,661,717,501] },
  { name: 'Dev2', from: 'Dev1', signal: '可验证奖励与语言反馈', scores: [740,707,720,558] },
  { name: 'Dev3', from: 'V3-Base', signal: 'Dev2 提供的推理样本与一般任务材料', scores: [781,712,781,621] },
  { name: 'R1', from: 'Dev3', signal: '推理奖励，后期加入通用偏好反馈', scores: [798,715,833,876] }
]
export const metrics = ['AIME 2024', 'GPQA Diamond', 'IFEval 严格通过', 'AlpacaEval 2.0 LC']

export function compareStages(a, b) {
  const [left, right] = [a, b].map(name => stages.find(s => s.name === name))
  if (!left || !right) throw new RangeError('请选择表中的两列')
  let text
  if (left === right) text = '选的是同一个检查点。'
  else if (right.from === a || left.from === b) {
    const [start, end] = right.from === a ? [a, b] : [b, a]
    text = '权重从 ' + start + ' 继续训练得到 ' + end + '。'
  } else if (right.from === left.from) text = '两者都从 ' + left.from + ' 开始训练，走了不同路线。'
  else text = '图中没有从其中一份权重直接训练出另一份的实线。'
  if ([a,b].includes('Dev2') && [a,b].includes('Dev3')) {
    text += 'Dev2 通过筛好的回答影响 Dev3。'
  }
  return { left, right, text, changes: left.scores.map((x,i) => right.scores[i] - x) }
}
