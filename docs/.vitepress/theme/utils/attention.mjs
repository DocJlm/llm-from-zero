// Authored three-position example from chapter 602; no model or remote service.
export function attentionExample(mode = 'causal', changed = false) {
  if (!['causal', 'unmasked', 'leak'].includes(mode)) throw new Error('Unknown attention mode')
  const input = [[1, 0], [0, 1], changed ? [10, -5] : [1, 1]]
  const x = mode === 'leak'
    ? input.map((row, i) => row.map((value, d) => value + (input[i + 1]?.[d] ?? 0)))
    : input.map(row => [...row])
  const values = x.map(([a, b]) => [2 * a, 4 * b])
  const scores = x.map(q => x.map(k => (q[0] * k[0] + q[1] * k[1]) / Math.sqrt(2)))
  const allowed = x.map((_, i) => x.map((_, j) => mode === 'unmasked' || j <= i))
  const weights = scores.map((row, i) => {
    const maximum = Math.max(...row.filter((_, j) => allowed[i][j]))
    const masses = row.map((score, j) => allowed[i][j] ? Math.exp(score - maximum) : 0)
    const total = masses.reduce((a, b) => a + b, 0)
    return masses.map(m => m / total)
  })
  const output = weights.map(row => [0, 1].map(d => row.reduce((sum, w, j) => sum + w * values[j][d], 0)))
  return { input, x, values, scores, allowed, weights, output }
}
