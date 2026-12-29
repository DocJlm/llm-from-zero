// A scalar counterexample for the eager, non-reentrant PyTorch 2.8 CPU path.
export function replayClosure(coefficient, early) {
  if (![2,3,-2].includes(coefficient) || typeof early !== 'boolean')
    throw new RangeError('请选择重建系数和提前停止方式')
  const input = 1.5
  const initial = 2
  const original = input * initial
  const rebuilt = input * coefficient
  const upstream = 2 * rebuilt
  return {
    original, output:original ** 2, rebuilt, tail:early ? null : rebuilt ** 2,
    upstream, gradient:upstream * initial,
    reference:2 * original * initial, independent:upstream * coefficient
  }
}
