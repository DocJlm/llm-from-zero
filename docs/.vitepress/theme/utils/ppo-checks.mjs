// One A and one B in the buffer. Only an accepted step consumes another supplied probability.
export function policyChecks(budget, target) {
  if (![1, 2, 3].includes(budget) || ![0.002, 0.01, 0.03].includes(target))
    throw new RangeError('请选择给出的循环上限和目标 KL')
  const given = [0.5, 0.55, 0.625, 0.70]
  const kl = p => (Math.log(0.5/p) + Math.log(0.5/(1-p))) / 2
  const threshold = 1.5 * target
  const checks = []
  let steps = 0
  for (let i = 0; i < budget; ++i) {
    const p = given[steps]
    const value = kl(p)
    const proceed = value <= threshold
    const outside = [2*p,2*(1-p)].filter(r => r < 0.8 || r > 1.2).length / 2
    checks.push({i,p,value,proceed,outside})
    if (!proceed) break
    ++steps
  }
  const last = checks.at(-1)
  return {checks, threshold, stopIter:last.i, entropy:Math.log(2), loggedKL:last.value,
    clipFraction:last.outside, steps, finalP:given[steps], finalKL:kl(given[steps])}
}
