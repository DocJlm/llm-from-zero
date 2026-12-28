export function repairRates(rows, omit = '') {
  if (omit && !rows.some(r => r.repo === omit)) throw new RangeError('Unknown repository')
  const retained = rows.filter(r => r.repo !== omit)
  if (!retained.length) throw new RangeError('Empty panel')
  const repositories = retained.map(({repo, both, bigOnly, smallOnly, neither}) => {
    const n = both + bigOnly + smallOnly + neither
    if (n <= 0) throw new RangeError('Empty repository')
    return { repo, n, big: both + bigOnly, small: both + smallOnly }
  })
  const sum = f => repositories.reduce((total, row) => total + f(row), 0)
  const n = sum(r => r.n)
  const rates = key => {
    const solved = sum(r => r[key])
    return { solved, issue: solved / n, repo: sum(r => r[key] / r.n) / repositories.length }
  }
  return { repositories, n, big: rates('big'), small: rates('small') }
}

export function outcomes(rows) {
  const counts = { tp: 0, fp: 0, fn: 0, tn: 0 }
  for (const row of rows) {
    if (!Object.hasOwn(counts, row.outcome)) throw new RangeError('Invalid label')
    counts[row.outcome]++
  }
  return counts
}

export function f1Terms({ tp, fp, fn }) {
  return [2 * tp, 2 * tp + fp + fn]
}

export function splitCards(rows) {
  return ['ACF', 'BDE'].map(ids => {
    const group = rows.filter(r => ids.includes(r.id))
    if (group.length !== 3) throw new RangeError('Expected three cards')
    return { ids, counts: outcomes(group) }
  })
}
