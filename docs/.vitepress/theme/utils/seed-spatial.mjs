const finite = x => typeof x === 'number' && Number.isFinite(x)
const point = p => Array.isArray(p) && p.length === 3 && p.every(finite)
export const length3 = p => Math.hypot(...p)
export const rotateY = (p, degrees) => {
  if (!point(p) || !finite(degrees)) throw new RangeError('finite point and angle required')
  const a = degrees * Math.PI / 180, c = Math.cos(a), s = Math.sin(a)
  return [c * p[0] + s * p[2], p[1], -s * p[0] + c * p[2]]
}
export function cameraPoint({ u = 2, v = 1, fx = 2, fy = 2, cx = 0, cy = 0, depth = 2, yaw = 0, tx = 0, ty = 0, tz = 0, convention = 'c2w' } = {}) {
  if (![u, v, fx, fy, cx, cy, depth, yaw, tx, ty, tz].every(finite) || fx <= 0 || fy <= 0 || depth <= 0 || !['c2w', 'w2c'].includes(convention)) throw new RangeError('invalid camera')
  const ray = [(u - cx) / fx, (v - cy) / fy, 1], camera = ray.map(x => x * depth), translation = [tx, ty, tz]
  const a = yaw * Math.PI / 180, c = Math.cos(a), s = Math.sin(a)
  const rotation = [[c, 0, s], [0, 1, 0], [-s, 0, c]], inverseRotation = [[c, 0, -s], [0, 1, 0], [s, 0, c]]
  const inverseTranslation = rotateY(translation.map(x => -x), -yaw)
  const matrix = (convention === 'c2w' ? rotation : inverseRotation).map((r, i) => [...r, (convention === 'c2w' ? translation : inverseTranslation)[i]])
  matrix.push([0, 0, 0, 1])
  // For displayed w2c, solve C = R_wc P + t_wc; for c2w, directly apply P = R_cw C + t_cw.
  const world = convention === 'c2w'
    ? rotateY(camera, yaw).map((x, i) => x + translation[i])
    : rotateY(camera.map((x, i) => x - inverseTranslation[i]), yaw)
  const wrongCamera = ray.map(x => x * depth / length3(ray))
  const wrongWorld = rotateY(wrongCamera, yaw).map((x, i) => x + translation[i])
  const restoredCamera = rotateY(world.map((x, i) => x - translation[i]), -yaw)
  return { ray, camera, world, matrix, intrinsics: [[fx, 0, cx], [0, fy, cy], [0, 0, 1]],
    range: length3(camera), radial: Math.hypot(camera[0], camera[1]), wrongCamera, wrongWorld,
    wrongPointDistance: length3(camera.map((x, i) => x - wrongCamera[i])),
    roundtrip: [fx * restoredCamera[0] / restoredCamera[2] + cx, fy * restoredCamera[1] / restoredCamera[2] + cy] }
}
export function pointMetrics(truth, prediction, threshold) {
  if (!Array.isArray(truth) || !truth.length || !truth.every(point) || !Array.isArray(prediction) || !finite(threshold) || threshold <= 0) throw new RangeError('invalid evaluation contract')
  const validCount = prediction.filter(point).length
  const base = { truthCount: truth.length, predictionCount: prediction.length, validCount, threshold }
  if (!prediction.length || validCount !== prediction.length) return { ...base, status: 'failed', reason: prediction.length ? '包含非有限或缺失坐标' : '没有预测点', precision: null, recall: null, f1: null, distance: null, predDistances: [], truthDistances: [] }
  const nearest = (p, candidates) => candidates.reduce((best, q, index) => {
    const distance = length3(p.map((x, i) => x - q[i]))
    return distance < best.distance ? { distance, index } : best
  }, { distance: Infinity, index: -1 })
  const predDistances = prediction.map(p => nearest(p, truth)), truthDistances = truth.map(p => nearest(p, prediction))
  const mean = xs => xs.reduce((sum, x) => sum + x, 0) / xs.length
  const precision = mean(predDistances.map(x => x.distance < threshold ? 1 : 0)), recall = mean(truthDistances.map(x => x.distance < threshold ? 1 : 0))
  return { ...base, status: 'ok', reason: '', precision, recall, f1: precision + recall ? 2 * precision * recall / (precision + recall) : 0,
    distance: (mean(predDistances.map(x => x.distance)) + mean(truthDistances.map(x => x.distance))) / 2, predDistances, truthDistances }
}
export function reconstructionScenario({ scale = 1.5, yaw = 30, tx = 2, observation = 'complete', noise = 0, aligned = true, threshold = .25 } = {}) {
  if (![scale, yaw, tx, noise].every(finite) || scale <= 0 || noise < 0 || typeof aligned !== 'boolean' || !['complete', 'missing', 'extra', 'invalid', 'empty'].includes(observation)) throw new RangeError('invalid reconstruction')
  const truth = [-1, 0, 1].flatMap(y => [-1, 0, 1].map(x => [x, y, 0]))
  let local = truth.map(p => [p[0] + noise, p[1], p[2]])
  if (observation === 'missing') local = local.slice(0, 6)
  if (observation === 'extra') local.push([3, 3, 0], [4, 3, 0], [3, 4, 0])
  if (observation === 'invalid') local[8] = null
  if (observation === 'empty') local = []
  const translation = [tx, 1, -.5]
  const raw = local.map(p => p === null ? null : rotateY(p, yaw).map((x, i) => scale * x + translation[i]))
  const predicted = aligned ? raw.map(p => p === null ? null : rotateY(p.map((x, i) => (x - translation[i]) / scale), -yaw)) : raw
  const metrics = pointMetrics(truth, predicted, threshold)
  return { truth, raw, predicted, translation, metrics,
    transform: { scale, yaw, translation, source: 'known teaching transform shared by the entire scene, not fitted per point' } }
}
export function binnedPoseAuc(rotationErrors, translationErrors, threshold = 3) {
  if (!Number.isInteger(threshold) || threshold <= 0 || !Array.isArray(rotationErrors) || !Array.isArray(translationErrors) || !rotationErrors.length || rotationErrors.length !== translationErrors.length) throw new RangeError('invalid AUC contract')
  const count = rotationErrors.length
  if (![...rotationErrors, ...translationErrors].every(x => finite(x) && x >= 0)) return { status: 'failed', count, binned: null, continuous: null, histogram: [], rows: [] }
  const histogram = Array(threshold).fill(0)
  const rows = rotationErrors.map((r, i) => {
    const t = translationErrors[i], error = Math.max(r, t), bin = error <= threshold ? Math.min(threshold - 1, Math.floor(error)) : null
    if (bin !== null) histogram[bin]++
    return { rotation: r, translation: t, error, bin }
  })
  let cumulative = 0, sum = 0
  for (const h of histogram) { cumulative += h / count; sum += cumulative }
  return { status: 'ok', count, rows, histogram, binned: sum / threshold,
    continuous: rows.reduce((sum, row) => sum + Math.max(0, 1 - row.error / threshold), 0) / count }
}
