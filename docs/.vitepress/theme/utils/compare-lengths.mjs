// Lab41 uses bias-free projections, two RMSNorms per layer and one final norm.
// Only the four documented variants are valid. The two runs may have different step counts.
export const budgets = [
  ['base', '原配置'],
  ['untied', '输出头单独存'],
  ['gated', '门控前馈层'],
  ['twoKV', '两组键和值']
]

export function compareLengths(name, fixed) {
  if (!budgets.some(([id]) => id === name) || !['tokens', 'steps'].includes(fixed)) {
    throw new RangeError('Unknown Lab41 comparison')
  }
  const kv = name === 'twoKV' ? 2 : 1
  const attention = 6 * (2 * 4 + kv * (4 + 3) + 2 * 3)
  const ffn = 6 * 12 * (name === 'gated' ? 3 : 2)
  const matrix = 2 * (attention + ffn) + 11 * 6
  const parameters = matrix + 8 * 6 + 5 * 6 + (name === 'untied' ? 11 * 6 : 0)
  const runs = [4, 8].map(length => {
    const steps = fixed === 'tokens' ? 1600 / (2 * length) : 100
    const tokens = 2 * length * steps
    const projection = 6 * tokens * matrix
    const core = 6 * tokens * length * 2 * 2 * (4 + 3)
    return {
      length, steps, tokens, projection, core, total: projection + core,
      rough: 6 * parameters * tokens, cache: 2 * 2 * length * kv * (4 + 3) * 2
    }
  })
  return { parameters, matrix, weights: 2 * parameters, adam: 16 * parameters, runs }
}
