// A fixed three-cell exercise. The page never evaluates reader-supplied Python.
export const cells = [
  { key: 'A', source: 'marks = [8, 6]', action: '从两次成绩开始' },
  { key: 'B', source: 'marks.append(10)', action: '追加一次满分' },
  { key: 'C', source: 'print(sum(marks) / len(marks))', action: '显示平均分' }
]

export function runCell(state, key) {
  const i = cells.findIndex(cell => cell.key === key)
  if (i < 0) throw new RangeError('Unknown cell')
  const execution = state.execution + 1
  const counts = state.counts.slice()
  const display = state.display.slice()
  counts[i] = execution
  display[i] = null
  let appended = state.appended
  let shownAt = state.shownAt
  if (key === 'A') appended = 0
  else if (appended === null) display[i] = 'NameError'
  else if (key === 'B') appended++
  else {
    const score = (14 + 10 * appended) / (2 + appended)
    display[i] = Number.isInteger(score) ? score.toFixed(1) : String(score)
    shownAt = appended
  }
  return {
    execution, counts, display, appended, shownAt,
    recent: [...state.recent.slice(-7), key]
  }
}

export function replay(order) {
  let state = {
    execution: 0, counts: [null, null, null], display: [null, null, null],
    appended: null, shownAt: null, recent: []
  }
  for (const key of order) state = runCell(state, key)
  return state
}

export function inspect(state) {
  const { appended, shownAt, recent, display } = state
  if (appended === null) {
    return recent.length ? '还没有 marks。先运行 A，再重试报错的格。' : '从空内核开始。先运行 A。'
  }
  if (display[2] === 'NameError') return 'C 报错时还没有成绩。现在已有数据，再运行 C 试试。'
  if (shownAt === null) return '现在有 ' + (appended + 2) + ' 次成绩。运行 C 才会显示平均分。'
  if (shownAt !== appended) {
    return '列表已有 ' + (appended + 2) + ' 项，C 显示的仍是 ' + (shownAt + 2) + ' 项的平均分。再运行 C。'
  }
  const total = 14 + 10 * appended
  return '用 ' + total + ' 除以 ' + (appended + 2) + '，显示 ' + display[2] + '。其中有 ' + appended + ' 次满分。'
}
