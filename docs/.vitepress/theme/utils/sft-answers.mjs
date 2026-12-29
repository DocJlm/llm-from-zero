// Each row ends with exactly one scored EOT. Outputs use greedy prefixes.
export function summarizeAnswers(answers, group, part) {
  if (!['all','known','missing'].includes(group) || !['all','content','end'].includes(part)) {
    throw new RangeError('Unknown answer group or target set')
  }
  const rows = answers.filter(r => group === 'all' || Boolean(r.missing) === (group === 'missing'))
  const count = rows.reduce((n, r) => n + (part === 'end' ? 1 : r.targets.length - Number(part === 'content')), 0)
  if (!count) throw new RangeError('No scored targets')
  const scores = [0, 1, 2].map(i => {
    let total = 0
    for (const { targets, models } of rows) {
      const { nll } = models[i]
      if (targets.at(-1) !== 285 || targets.length !== nll.length || !nll.every(Number.isFinite)) {
        throw new RangeError('Expected one loss per target, including EOT')
      }
      const chosen = part === 'all' ? nll : part === 'end' ? nll.slice(-1) : nll.slice(0, -1)
      for (const value of chosen) total += value
    }
    return total / count
  })
  return { rows, count, scores }
}
