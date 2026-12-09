// One tracked JSON file, no merge in progress. Order matches `git status --short`.
export function versions(head = 10, staged = 12, work = 10) {
  if (![head, staged, work].every(n => n === 10 || n === 12)) {
    throw new RangeError('首条记录只能选 10 或 12 题')
  }
  return { head, staged, work }
}

export function change({ head, staged, work }, action) {
  switch (action) {
    case 'edit': return versions(head, staged, work === 10 ? 12 : 10)
    case 'stage': return versions(head, work, work)
    case 'unstage': return versions(head, head, work)
    case 'commit': return versions(staged, staged, work)
    case 'restart': return versions(10, 10, 10)
    case 'puzzle': return versions()
    default: throw new RangeError('未知的练习动作')
  }
}

export function compare({ head, staged, work }) {
  const diff = (before, after) => before === after ? [] : [before, after]
  const code = (head === staged ? ' ' : 'M') + (staged === work ? ' ' : 'M')
  return {
    status: code === '  ' ? '' : code,
    canCommit: staged !== head,
    localRate: 24 / (30 + work),
    savedRate: 24 / (30 + staged),
    diffs: {
      endpoints: diff(head, work),
      staged: diff(head, staged),
      working: diff(staged, work)
    }
  }
}
