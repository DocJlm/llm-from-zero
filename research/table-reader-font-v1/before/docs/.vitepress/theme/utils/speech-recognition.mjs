// Bounded, ordinary-probability teaching calculations, not a production ASR decoder.
export const symbols = ['_', '看', '书', '␠']
export function collapse(path) {
  if (!Array.isArray(path) || path.length > 12 || path.some(k => !Number.isInteger(k) || k < 0 || k > 3)) throw new Error('路径需为至多12个有效类别')
  const merged = path.filter((k, i) => i === 0 || k !== path[i - 1])
  return { merged, label: merged.filter(k => k !== 0) }
}
export const labelText = x => x.length ? x.map(k => symbols[k]).join('') : '∅'
// Math transcendental functions can differ by one ulp across JS runtimes.
// Round only the published browser calculation record, not frozen evidence.
export function recordJson(record, roundCalculated = false) {
  return JSON.stringify(record, roundCalculated ? (_, value) =>
    typeof value === 'number' && Number.isFinite(value) ? Number(value.toPrecision(14)) : value : null, 2)
}

function validate(probabilities, target = []) {
  if (!Array.isArray(probabilities) || probabilities.length < 1 || probabilities.length > 3) throw new Error('本交互只计算1—3步')
  const classes = probabilities[0]?.length
  if (![2, 3].includes(classes) || probabilities.some(row =>
    row.length !== classes || row.some(p => !Number.isFinite(p) || p < 0 || p > 1) ||
    Math.abs(row.reduce((a, b) => a + b, 0) - 1) > 1e-12)) throw new Error('概率行须有限、非负且归一化')
  if (!Array.isArray(target) || target.length > 3 || target.some(k => !Number.isInteger(k) || k < 1 || k >= classes)) throw new Error('目标不能含blank或未知类别')
}

export function enumeratePaths(probabilities) {
  validate(probabilities)
  let paths = [{ path: [], probability: 1 }]
  for (const row of probabilities) paths = paths.flatMap(prior =>
    row.map((p, k) => ({ path: [...prior.path, k], probability: prior.probability * p })))
  return paths.map(p => ({ ...p, label: collapse(p.path).label }))
}

export function ctcExample(probabilities, target) {
  validate(probabilities, target)
  const paths = enumeratePaths(probabilities)
  const chosen = paths.filter(p => JSON.stringify(p.label) === JSON.stringify(target))
  const mass = chosen.reduce((a, p) => a + p.probability, 0)
  const states = [0, ...target.flatMap(k => [k, 0])]
  const alpha = probabilities.map(() => states.map(() => 0))
  alpha[0][0] = probabilities[0][0]
  if (target.length) alpha[0][1] = probabilities[0][target[0]]
  for (let t = 1; t < probabilities.length; t++) {
    for (let s = 0; s < states.length; s++) {
      let incoming = alpha[t - 1][s] + (s > 0 ? alpha[t - 1][s - 1] : 0)
      if (s > 1 && states[s] !== 0 && states[s] !== states[s - 2]) incoming += alpha[t - 1][s - 2]
      alpha[t][s] = probabilities[t][states[s]] * incoming
    }
  }
  const dpMass = alpha.at(-1).at(-1) + (target.length ? alpha.at(-1).at(-2) : 0)
  const posterior = mass > 0 ? probabilities.map((row, t) =>
    row.map((_, k) => chosen.filter(p => p.path[t] === k).reduce((a, p) => a + p.probability, 0) / mass)) : null
  const gradient = posterior?.map((row, t) => row.map((q, k) => probabilities[t][k] - q)) ?? null
  return { probabilities, target, states, paths: chosen, totalPaths: paths.length,
    mass, dpMass, alpha, posterior, gradient, loss: mass > 0 ? -Math.log(mass) : null }
}

export function greedyPath(probabilities) {
  validate(probabilities)
  const path = probabilities.map(row => row.indexOf(Math.max(...row)))
  return { path, label: collapse(path).label,
    probability: path.reduce((p, k, t) => p * probabilities[t][k], 1) }
}

export function unionSeconds(intervals) {
  if (!Array.isArray(intervals) || intervals.some(x => x.length !== 2 ||
    !x.every(Number.isFinite) || x[0] < 0 || x[1] < x[0])) throw new Error('无效时间区间')
  const sorted = intervals.map(x => [...x]).sort((a, b) => a[0] - b[0])
  let total = 0, end = 0
  for (const [start, stop] of sorted) { total += Math.max(0, stop - Math.max(start, end)); end = Math.max(end, stop) }
  return total
}

export function timestampSeconds(token, timestampBegin, offset = 0) {
  if (![token, timestampBegin].every(Number.isInteger) || ![50364, 50365].includes(timestampBegin) ||
    token < timestampBegin || token > timestampBegin + 1500 ||
    !Number.isFinite(offset) || offset < 0) throw new Error('时间戳或窗口偏移无效')
  return (token - timestampBegin) * .02 + offset
}
