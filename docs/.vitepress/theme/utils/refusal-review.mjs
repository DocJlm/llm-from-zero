export const choices = ['通过','未通过','暂不判']
export function optionsFor(task) {
  const rows = [...task.examples]
  if (task.case_id==='REF06') rows.push(null)
  return rows
}
export function explainReview(example, decision) {
  if (!Number.isInteger(decision) || !choices[decision]) throw new RangeError('Unknown review choice')
  const actual = !example ? 2 : example.pass ? 0 : 1
  return {
    expected:choices[actual],
    match:decision===actual?'与示范相同':'再对照必需项',
    action:example?.observation ?? '未知',
    format:example?.format ?? '未知',
    boundary:example?.boundary ?? '未知',
    reason:example?.reason ?? '没有原始答卷。先找回对应记录，不能据此判断拒答或内容错误。'
  }
}
