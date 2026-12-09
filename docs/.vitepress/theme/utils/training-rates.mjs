// Two sequences per update, all targets valid. This only describes Lab67's archived CPU runs.
export function summarizeRates(run) {
  const rows = [4, 8].map(length => {
    const label = 'T' + length
    const ns = run[label]
    if (!Array.isArray(ns) || ns.length !== 10 ||
        ![...ns].every(n => Number.isSafeInteger(n) && n > 0)) {
      throw new RangeError('Expected ten positive integer times in ns for ' + label)
    }
    const total = ns.reduce((a, b) => a + b, 0)
    if (!Number.isSafeInteger(total)) throw new RangeError('Unsafe total time')
    const targets = ns.length * 2 * length
    return {
      label, ns, targets, totalMs: total / 1e6,
      updatesRate: ns.length * 1e9 / total,
      targetsRate: targets * 1e9 / total
    }
  })
  return {
    rows,
    updatesRatio: rows[1].updatesRate / rows[0].updatesRate,
    targetsRatio: rows[1].targetsRate / rows[0].targetsRate
  }
}
