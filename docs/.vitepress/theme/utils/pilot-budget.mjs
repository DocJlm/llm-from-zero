// One invalid card answer, one winning table answer. All subsets are equally likely.
export function pilotBudget(total, mode) {
  if (![6,8].includes(total) || !['even','hint','swapped'].includes(mode)) {
    throw new RangeError('请选择总槽数和分配方式')
  }
  const pilots = mode === 'even' ? 0 : 2
  const cards = mode === 'even' ? total / 2 : mode === 'hint' ? 1 : total - 3
  const tables = total - pilots - cards
  const cardWins = cards === 1 ? 5 : 6
  const tableWins = tables
  return { pilots, cards, tables, cardWins, tableWins, wins: cardWins + tableWins }
}

export function proportion(n, d) {
  let a = n, b = d
  while (b) [a, b] = [b, a % b]
  return d === a ? String(n / d) : (n / a) + '/' + (d / a)
}
