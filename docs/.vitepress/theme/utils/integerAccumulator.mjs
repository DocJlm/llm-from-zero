// Lab77 scalar_affine, valid nibbles only. The additional inputs belong to the chapter.
const weights = [0, 1, 4, 6, 15]
const input = [15, 15, 4, 15, 15]
const maximum = [15, 15, 15, 15, 15]
export const examples = [
  { name: '原来五对', w: weights, x: input },
  { name: '自身点积', w: weights, x: weights },
  { name: '全取最大码', w: maximum, x: maximum }
]

export function accumulate(example, bits, reverse) {
  const half = 2 ** (bits - 1)
  const order = example.w.map((_, i) => i)
  if (reverse) order.reverse()
  let exact = 0, wrap = 0, clip = 0
  const steps = order.map(i => {
    const product = (example.w[i] - 4) * (example.x[i] - 4)
    exact += product
    // JavaScript % is a remainder. Use the low bits directly for these 8–11 bit examples.
    wrap = ((wrap + product + half) & (2 * half - 1)) - half
    clip = Math.max(-half, Math.min(half - 1, clip + product))
    return { term: i + 1, product, exact, wrap, clip, outside: exact < -half || exact >= half }
  })
  return { low: -half, high: half - 1, steps, first: steps.findIndex(s => s.outside) + 1 }
}
