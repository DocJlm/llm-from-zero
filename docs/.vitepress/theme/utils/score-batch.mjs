// Four independent draws at the same old policy. Update the logit just once.
export function scoreBatch(actions) {
  if (typeof actions !== 'string' || !/^[AB]{4}$/.test(actions)) throw new TypeError('需要四次 A 或 B')
  const rows = [...actions].map(action => {
    const reward = action === 'A' ? 3 : 1
    return { action, reward, direction: reward * (Number(action === 'A') - 1 / 4) }
  })
  const mean = rows.reduce((sum, r) => sum + r.direction, 0) / rows.length
  const logit = Math.log(1 / 3) + 0.1 * mean
  return {
    rows,
    numerator: rows.reduce((p, r) => p * (r.action === 'A' ? 1 : 3), 1),
    mean,
    updated: 1 / (1 + Math.exp(-logit))
  }
}
