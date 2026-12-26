// Two equally weighted questions. Only the prefix IDs may determine the distribution.
export function sharedPrefix([a, b]) {
  return a.ids.length === b.ids.length && a.ids.every((id, i) => id === b.ids[i])
}

export function pairScore(pair, firstA, secondA) {
  const shared = sharedPrefix(pair)
  const second = shared ? firstA : secondA
  if (![firstA, second].every(n => Number.isInteger(n) && n >= 0 && n <= 100)) {
    throw new RangeError('请用 0 至 100 的整数表示百分比')
  }
  const correct = [firstA, 100 - second]
  const mean = (correct[0] + correct[1]) / 2
  const loss = correct.includes(0) ? Infinity : Math.abs((Math.log(correct[0] / 100) + Math.log(correct[1] / 100)) / 2)
  return { shared, correct, mean, loss }
}
