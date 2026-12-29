const reference = [.1, .6, .3]
const distributions = new Map([
  ['table', [.2, .3, .5]], ['swap', [.5, .3, .2]], ['equal', reference]
])

export function klGradient(key, k, attached) {
  const c = distributions.get(key)
  if (!c || ![1,2,3].includes(k) || typeof attached !== 'boolean') throw new RangeError('请使用给出的概率表和求导方式')
  const ratios = c.map((p, i) => Math.log(p / reference[i]))
  const values = ratios.map(d => [d, d*d/2, Math.expm1(-d)+d][k-1])
  const slopes = ratios.map(d => [1, d, -Math.expm1(-d)][k-1])
  const meanOf = xs => c.reduce((sum,p,i) => sum + p * xs[i], 0)
  const kl = meanOf(ratios)
  const mean = meanOf(values)
  const slope = meanOf(slopes)
  const rows = c.map((p,i) => {
    const direct = p * (slopes[i] - slope)
    const outer = p * (values[i] - mean)
    return { token:'ABC'[i], p, ref:reference[i], direct, outer,
      result:direct + (attached ? outer : 0), target:p * (ratios[i] - kl) }
  })
  return { kl, mean, rows, sameValue:Math.abs(mean-kl) < 1e-12,
    sameGradient:rows.every(row => Math.abs(row.result-row.target) < 1e-12) }
}
