const path = {
  A: { length: 2, reward: 1, score: [0.75, -0.5] },
  B: { length: 3, reward: 0, score: [-0.25, 0.5] },
  C: { length: 5, reward: 0, score: [-0.25, -0.5] }
}

// At the old policy all ratios equal one. Only the first token has a nonzero score.
export function groupWeights(id) {
  if (typeof id !== 'string' || !/^[ABC]{4}$/.test(id)) throw new RangeError('请选择四条路径')
  const group = Array.from(id, name => path[name])
  const tokens = group.reduce((n, b) => n + b.length, 0)
  const mean = group.reduce((s, b) => s + b.reward, 0) / 4
  const centered = group.map(b => b.reward - mean)
  function row(label, divisor, scale = () => 1) {
    const sums = [0, 0, 0]
    group.forEach(({ length, score }, i) => {
      const w = centered[i] * scale(length)
      sums[0] += w * length
      sums[1] += w * score[0]
      sums[2] += w * score[1]
    })
    return { label, sums: sums.map(x => x / divisor) }
  }
  return { tokens, mean, centered, rows: [
    // LCM(2,3,5) = 30. Divide once so ties at the displayed precision stay exact.
    row('逐份除长度，再除 4', 120, length => 30 / length),
    row('全组除以 ' + tokens, tokens),
    row('固定除以 4 × 5', 20),
    row('只除回答数 4', 4)
  ] }
}

export function showWeight(value) {
  return Math.abs(value) < 0.0000005 ? '0.000000' : value.toFixed(6)
}
