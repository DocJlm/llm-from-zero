// Only the fixed cases replayed by fraction-replay.py. This is not a parser for arbitrary text.
const cases = ['8/2', '4/2', '4/0', '4', '4.0', '5', '4e1', '4/1']

export function compareRewards(records, second, rule) {
  if (!['parts','lab'].includes(rule) || !cases.slice(1).includes(second)) {
    throw new RangeError('请选择练习中的答案和检查规则')
  }
  const data = new Map(records.map(r => [r.field, r]))
  if (records.length !== cases.length || !cases.every(c => data.has(c))) {
    throw new Error('答案记录缺失或重复')
  }
  const lab = rule === 'lab'
  const rows = ['8/2', second].map((field, i) => {
    const r = data.get(field)
    const parts = lab ? r.lab.slice(0, 2) : r.parts
    const sum = lab ? r.lab[2] : r.sum
    if (!r.first || !field.startsWith(r.first) || !Number.isFinite(sum) ||
        parts.length !== (lab ? 2 : 3) || !parts.every(Number.isFinite) ||
        Math.abs(parts.reduce((a,b) => a+b, 0) - sum) > 1e-9) throw new Error('分项与总分不符')
    const read = lab ? field : r.first
    const rest = field.slice(read.length)
    let note = '取到 ' + read
    if (lab) {
      if (r.state === 'correct') note = '等于 4'
      else if (r.state === 'incorrect') note = '等于 ' + r.value + '，答错'
      else note = field === '4/0' ? '分母为零' : '语法不支持'
    }
    return { name:i ? '乙' : '甲', field, read, rest, note, parts, sum }
  })
  const [a,b] = rows
  const winner = a.sum === b.sum ? '两份同分' : a.sum > b.sum ? '甲得分高' : '乙得分高'
  return { rows, winner, labels:lab ? ['格式','答对'] : ['标签','整段','首个数'] }
}
