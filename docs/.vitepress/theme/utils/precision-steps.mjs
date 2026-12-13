// Four distinct records, three relevant. Keep exact fractions for the paper exercise.
function fraction(n, d) {
  let a = n
  let b = d
  while (b) [a, b] = [b, a % b]
  return d === a ? String(n / a) : (n / a) + '/' + (d / a)
}

export function precisionSteps(dPosition, depth) {
  for (const x of [dPosition, depth]) {
    if (!Number.isInteger(x) || x < 1 || x > 4) throw new RangeError('名次必须是 1 到 4 的整数')
  }
  const order = ['B', 'A', 'C']
  const positives = order.length
  order.splice(dPosition - 1, 0, 'D')
  let hits = 0
  let first = 0
  // 12 is divisible by every possible rank here, so a single integer holds the sum.
  let twelfths = 0
  const rows = order.map((id, i) => {
    const rank = i + 1
    const included = rank <= depth
    const earns = included && id !== 'D'
    if (earns) {
      hits++
      first ||= rank
      twelfths += hits * (12 / rank)
    }
    return {
      rank, id, included, earns,
      contribution: earns ? hits + '/' + rank : included ? '0' : '—',
      fill: earns ? hits / rank : 0
    }
  })
  const denominator = 12 * positives
  return {
    rows, hits, precision: fraction(hits, depth),
    rr: first ? fraction(1, first) : '0',
    ap: fraction(twelfths, denominator),
    terms: rows.filter(row => row.earns).map(row => row.contribution),
    // H02's only relevant record is first, so AP for that query is 1 at all four depths.
    mapWithH02: fraction(twelfths + denominator, 2 * denominator)
  }
}
