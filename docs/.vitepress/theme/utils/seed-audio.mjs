function number(x, lo, hi) {
  if (typeof x !== 'number' || !Number.isFinite(x) || x < lo || x > hi) throw new RangeError('invalid number')
  return x
}
export function contextEvidence(alpha, threshold) {
  number(alpha, 0, 20); number(threshold, 0, 1)
  const acoustic = [.8, .19, .01], context = [.1, .2, .7]
  const rows = acoustic.map((p, i) => ({ label: ['星河', '星禾', '星核'][i], acoustic: p, context: context[i], joint: (p + alpha * context[i]) / (1 + alpha), allowed: p >= threshold }))
  const best = r => r.length ? r.reduce((a, b) => b.joint > a.joint ? b : a).label : null
  return { rows, weight: alpha / (1 + alpha), before: best(rows), after: best(rows.filter(r => r.allowed)), mass: rows.reduce((s, r) => s + r.joint, 0) }
}
export function interpretationTrace(now, policy) {
  number(now, 0, 18)
  if (!['stable', 'late-tail', 'omit'].includes(policy)) throw new RangeError('invalid policy')
  const end = [2, 5, 9], at = policy === 'late-tail' ? [3, 10, 14] : [3, 6, 10]
  const text = ['把蓝杯留在桌上', '红杯交给小林', '先别拿走钥匙']
  const rows = end.map((e, i) => {
    const delivery = policy === 'omit' && i === 1 ? null : at[i]
    const completeInput = e < now, committed = delivery !== null && delivery <= now
    return { id: i + 1, text: text[i], end: e, delivery, completeInput, committed, lag: committed ? delivery - e : null, omitted: policy === 'omit' && i === 1 }
  })
  const committed = rows.filter(x => x.committed), all = committed.length === 3
  return { rows, coverage: committed.length, denominator: 3, firstStable: committed.length ? Math.min(...committed.map(x => x.delivery)) : null,
    coveredMeanLag: committed.length ? committed.reduce((s, x) => s + x.lag, 0) / committed.length : null,
    fullMeanLag: all ? committed.reduce((s, x) => s + x.lag, 0) / 3 : null }
}
export function timeReward(ratio, c) {
  number(ratio, 0, 3); number(c, .1, 2)
  return Math.max(-1, Math.min(1, 1 - Math.max(0, ratio - 1) / c))
}
export function rewardChoices(qualityWeight) {
  number(qualityWeight, 0, 2)
  return [{ label: '完整', ratio: 1, quality: 1 }, { label: '遗漏后半句', ratio: .5, quality: .4 }, { label: '拖长', ratio: 1.5, quality: .95 }]
    .map(x => ({ ...x, time: timeReward(x.ratio, .5), total: timeReward(x.ratio, .5) + qualityWeight * x.quality }))
}
export function lagReward(meanLag, target) {
  number(meanLag, 0, 10); number(target, 0, 10)
  return -Math.max(target, meanLag)
}
export function adaptiveKL(gain, observedRatio) {
  number(gain, 0, 6); number(observedRatio, 0, 2)
  // Compare at the endpoints before subtraction. In binary, .8 - 1 is slightly above -.2.
  const error = observedRatio <= .8 ? -.2 : observedRatio >= 1.2 ? .2 : observedRatio - 1
  const factor = 1 + gain * error
  return { error, factor, positive: factor > 0 }
}
