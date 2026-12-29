const slopes = [1, 2, 0]

function distribution(w) {
  const weights = slopes.map(slope => Math.exp(slope * w))
  const total = weights.reduce((x, y) => x + y, 0)
  return weights.map(value => value / total)
}

export function sharedStep(start, chosen, reward) {
  if (![-1, 0, 1].includes(start) || !['A', 'B', 'C'].includes(chosen) || ![-3, 0, 3].includes(reward))
    throw new RangeError('请选择给出的起点、动作和奖励')
  const w = start * Math.LN2
  const old = distribution(w)
  const index = 'ABC'.indexOf(chosen)
  const terms = slopes.map((slope, i) => slope * (Number(i === index) - old[i]))
  // Use the exact symmetry at w = 0 to avoid reporting a floating-point remainder as a step.
  const score = start === 0 && index === 0 ? 0 : terms.reduce((a, b) => a + b, 0)
  const next = w + 0.1 * reward * score
  const updated = distribution(next)
  return {
    w, next, score, direction: reward * score || 0,
    rows: slopes.map((slope, i) => ({
      token: 'ABC'[i], slope, term: terms[i],
      z: slope * w, afterZ: slope * next, p: old[i], afterP: updated[i]
    }))
  }
}
