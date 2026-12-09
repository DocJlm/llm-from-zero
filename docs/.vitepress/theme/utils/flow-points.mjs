// Every preview has the same ten method/budget pairs and the first 256 slots in source order.
export const previewCount = 256
const costs = { euler: 1, midpoint: 2, rk4_3_8: 4 }
const distance = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1])
const same = (p, q) => p[0] === q[0] && p[1] === q[1]

export function validatePoints (data, route, split) {
  const count = split === 'dev' ? 1024 : split === 'test' ? 4096 : 0
  if (!count || data?.route !== route || data.split !== split || data.count !== count ||
      !Number.isFinite(data.extent) || data.extent <= 0) throw Error('Wrong point set')
  const point = p => Array.isArray(p) && p.length === 2 &&
    p.every(v => Number.isFinite(v) && Math.abs(v) <= data.extent)
  const cloud = pts => Array.isArray(pts) && pts.length === previewCount && pts.every(point)
  if (!cloud(data.baseline) || !Array.isArray(data.rows) || data.rows.length !== 10) throw Error('Missing points')
  const seen = new Set()
  for (const row of data.rows) {
    const { nfe, steps, method, mean, maximum, sliced, worst, actual, fine, dots } = row
    const key = method + '/' + nfe
    if (!Object.hasOwn(costs, method) || typeof method !== 'string' || ![1, 4, 16, 64].includes(nfe) ||
        !Number.isInteger(steps) || steps * costs[method] !== nfe || seen.has(key)) throw Error('Wrong solver grid')
    seen.add(key)
    if (![mean, maximum, sliced].every(v => Number.isFinite(v) && v >= 0) || mean > maximum ||
        !Number.isInteger(worst) || worst < 0 || worst >= count || !cloud(dots) || !point(actual) || !point(fine) ||
        Math.abs(distance(actual, fine) - maximum) > 1e-12 ||
        (worst < previewCount && (!same(dots[worst], actual) || !same(data.baseline[worst], fine))) ||
        dots.some((p, i) => distance(p, data.baseline[i]) > maximum + 1e-12)) throw Error('Bad point data')
  }
  return data
}

export function selectedPoint (data, row, slot) {
  if (slot === null) return { id: row.worst, actual: row.actual, fine: row.fine, distance: row.maximum }
  if (!Number.isInteger(slot) || slot < 0 || slot >= previewCount) throw RangeError('Slot outside preview')
  const actual = row.dots[slot], fine = data.baseline[slot]
  return { id: slot, actual, fine, distance: distance(actual, fine) }
}

export function formatDistance (value) {
  return value > 0 && value < 1e-6 ? value.toExponential(3) : value.toFixed(6)
}
