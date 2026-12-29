// Lab23 IDs, always in increasing order. The other five entries are masked.
const ids = [1, 6]

// Only for this exercise, where p is close to 1/2. The adjacent binary16
// values are 1/2 - 2^-12 and 1/2 + 2^-11. Both midpoints round to 1/2.
function halfNearMiddle(p) {
  const left = .5 - 2 ** -12, right = .5 + 2 ** -11
  if (p < left || p > right) throw new RangeError('Probability outside the small example')
  return p < .5 - 2 ** -13 ? left : p > .5 + 2 ** -12 ? right : .5
}

export function greedyDecision(higher, temperature, bits) {
  if (![null, 1, 6].includes(higher) || ![1, 4].includes(temperature) || ![16, 32].includes(bits)) {
    throw new RangeError('Choose an available score row, temperature and precision')
  }
  const scores = ids.map(id => id === higher ? 1 / (1024 * temperature) : 0)
  const weights = scores.map(x => Math.exp(x - Math.max(...scores)))
  const reference = weights.map(x => x / (weights[0] + weights[1]))
  const saved = reference.map(bits === 16 ? halfNearMiddle : Math.fround)
  const first = list => ids[list.indexOf(Math.max(...list))]
  const kept = ids.filter((id, i) => saved[i] === Math.max(...saved))
  return { scores, reference, saved, scoreID: first(scores), savedID: first(saved), kept }
}
