const errors = new Map([
  ['exact', [0, 0, 0]],
  ['common-child-error', [0.3, 2, 2]],
  ['asymmetric-error', [0.3, 2, -1]]
])

// Enumerate the actual path probabilities. Neither four equally weighted rows
// nor the separate eight-row actor batch represent this distribution.
export function gaeBias(gamma, lam, critic) {
  if (![0.9, 1].includes(gamma) || ![0, 0.8, 1].includes(lam) || !errors.has(critic))
    throw new RangeError('设置不在 Lab59 的枚举范围内')
  const [root, ea, eb] = errors.get(critic)
  const current = 1 / 3 + gamma + root
  const paths = [
    [1/4, 1, 3, 2 + ea, 2/3], [1/12, 1, -1, 2 + ea, 2/3],
    [1/6, 0, 2, 0.5 + eb, -1/3], [1/2, 0, 0, 0.5 + eb, -1/3]
  ].map(([weight, first, last, child, score]) => {
    const delta = first + gamma * child - current
    const estimate = delta + gamma * lam * (last - child)
    return { weight, value: score * estimate }
  })
  const mean = paths.reduce((m, r) => m + r.weight * r.value, 0)
  const variance = paths.reduce((v, r) => v + r.weight * (r.value - mean) ** 2, 0)
  const target = 2/9 * (1 + 1.5 * gamma)
  const bias = 2/9 * gamma * (1 - lam) * (ea - eb)
  return { ea, eb, mean, variance, bias, target }
}
