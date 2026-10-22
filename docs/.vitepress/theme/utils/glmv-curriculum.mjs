export const P_VALUES = [0, .1, .5, .9, 1]
export const K_VALUES = [1, 2, 4, 8]
export const OBSERVED_VALID = [.5, .25, 1, .5, 0, .25]
export const TARGET = 8

export function usefulProbability(p, k) {
  if (!P_VALUES.includes(p) || !K_VALUES.includes(k)) throw new RangeError('Unsupported teaching case')
  return Math.max(0, Math.min(1, 1 - p ** k - (1 - p) ** k))
}
export function mass(m, n, q) {
  if (n < 0 || n > m) return 0
  let choose = 1
  for (let i = 1; i <= n; i++) choose *= (m - i + 1) / i
  return choose * q ** n * (1 - q) ** (m - n)
}
export function tail(m, target, q) {
  let total = 0
  for (let n = target; n <= m; n++) total += mass(m, n, q)
  return Math.max(0, Math.min(1, total))
}
export function pool(p, k, attempts = '10') {
  const q = usefulProbability(p, k)
  if (typeof attempts !== 'string' || !/^\d+$/.test(attempts.trim()) || +attempts < 1 || +attempts > 128)
    return {valid: false, error: '尝试组数请填1至128的整数。'}
  const m = +attempts
  const min95 = q === 0 ? null : Array.from({length: 128}, (_, i) => i + 1).find(n => tail(n, TARGET, q) >= .95) ?? null
  return {valid: true, p, k, m, q, expected: m * q, probability: tail(m, TARGET, q),
    expectationBudget: q === 0 ? null : Math.ceil(TARGET / q), min95,
    answersPerRetained: q === 0 ? null : k / q,
    histogram: Array.from({length: k + 1}, (_, n) => ({correct: n, probability: mass(k, n, p), retained: n > 0 && n < k}))}
}
export function curriculum(k = 4, selectedStep = 1) {
  if (!K_VALUES.includes(k) || !Number.isInteger(selectedStep) || selectedStep < 1 || selectedStep > 6)
    throw new RangeError('Unsupported curriculum case')
  const qs = [0, .1, .5, .9].map(p => usefulProbability(p, k)), total = qs.reduce((a,b) => a+b, 0)
  let ratio = 2, qEma = .5
  const trace = OBSERVED_VALID.map((q, i) => {
    const raw = q === 0 ? null : 1/q, capped = raw === null ? 8 : Math.min(raw, 8)
    ratio = .5*capped + .5*ratio
    qEma = .5*q + .5*qEma
    return {step: i+1, observed: q, raw, capped: raw === null || raw > 8,
      ratio, inverse: 1/qEma, attempts: Math.ceil(TARGET*ratio)}
  })
  return {k, defined: total > 0,
    domains: qs.map((q,i) => ({name: 'ABCD'[i], p: [0,.1,.5,.9][i], q, share: total ? q/total : null})),
    trace, selected: trace[selectedStep-1]}
}
export function decimal(v) { return v === null ? '无定义' : String(Number(v.toFixed(6))) }
export function percent(v) { return v === null ? '无定义' : `${Number((v*100).toFixed(4))}%` }
