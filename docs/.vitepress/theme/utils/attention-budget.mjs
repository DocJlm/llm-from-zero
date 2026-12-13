// One axis at a time. Vaswani et al. (NIPS 2017), Table 3, rows A/B and FFN-only C.
// Dimensions only. No interpolation of scores or estimates of device memory.
export const variants = {
  heads: { label: 'A · 头数', values: [1, 4, 8, 16, 32], base: 8 },
  key: { label: 'B · 键宽', values: [16, 32, 64], base: 64 },
  hidden: { label: 'C · 前馈内宽', values: [1024, 2048, 4096], base: 2048 }
}

export function attentionBudget(axis, value) {
  if (!Object.hasOwn(variants, axis) || !variants[axis].values.includes(value))
    throw new RangeError('请选择表 3 中的单项设置')
  const d = 512, layers = 6, source = 3, target = 4
  const heads = axis === 'heads' ? value : variants.heads.base
  const key = axis === 'key' ? value : d / heads
  const val = d / heads
  const hidden = axis === 'hidden' ? value : variants.hidden.base
  const projection = 2 * d * heads * (key + val)
  const feedForward = 2 * d * hidden
  const matrices = layers * (3 * projection + 2 * feedForward)
  const scores = heads * layers * (source ** 2 + source * target + target ** 2)
  const legal = scores - heads * layers * target * (target - 1) / 2
  return { heads, key, val, hidden, projection, feedForward, matrices, scores, legal }
}
