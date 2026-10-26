// Original teaching arithmetic. Historical values: Hyper-BAGEL v1, tables 2 and 3.
function finite(value, low, high, label, integer = false) {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < low || value > high || (integer && !Number.isInteger(value))) throw new RangeError(label)
  return value
}
function distribution(values) {
  if (!Array.isArray(values) || values.length !== 3) throw new RangeError('three probabilities required')
  values.forEach(x => finite(x, 0, 100, 'probability in percent'))
  if (Math.abs(values.reduce((a, b) => a + b, 0) - 100) > 1e-9) throw new RangeError('probabilities must sum to 100')
  return values
}
export function rewardScores(a, b, mode = 'raw') {
  if (!['raw', 'binary'].includes(mode)) throw new RangeError('reward mode')
  const score = values => {
    const [yes, no] = distribution(values)
    return mode === 'raw' ? yes / 100 : yes + no === 0 ? null : yes / (yes + no)
  }
  const scores = [score(a), score(b)]
  const winner = scores.includes(null) ? 'unavailable' : Math.abs(scores[0] - scores[1]) < 1e-12 ? 'tie' : scores[0] > scores[1] ? 'A' : 'B'
  return { scores, winner }
}
export function netPreference(good, same, bad) {
  for (const x of [good, same, bad]) finite(x, 0, 1000, 'nonnegative integer count', true)
  const total = good + same + bad
  return { total, net: total ? (good - bad) / total : null, win: total ? good / total : null, tie: total ? same / total : null }
}
export function imageCost(before, after, perCall, overhead) {
  finite(before, 1, 10000, 'before calls', true); finite(after, 1, 10000, 'after calls', true)
  finite(perCall, .01, 1000, 'positive call cost'); finite(overhead, 0, 10000, 'fixed overhead')
  const oldCost = overhead + before * perCall, newCost = overhead + after * perCall
  return { before, after, perCall, overhead, oldCost, newCost, callRatio: before / after, requestRatio: oldCost / newCost }
}
const quality = {
  generation: {
    calls: 100, labels: ['单对象', '两对象', '计数', '颜色', '位置', '颜色属性', '整体'],
    baseline: [.9875, .9520, .8281, .9415, .7400, .7350, .8640],
    six: [.9938, .9394, .8562, .9388, .7175, .7425, .8647],
    one: [.9719, .8586, .7500, .9043, .6725, .6200, .7962],
    unit: 'GenEval原始分数', table: '表2',
  },
  editing: {
    calls: 132, labels: ['英文：语义一致', '英文：画质', '英文：整体', '中文：语义一致', '中文：画质', '中文：整体'],
    baseline: [7.506, 6.808, 6.602, 7.533, 6.849, 6.610],
    six: [7.448, 6.757, 6.612, 7.568, 6.808, 6.671],
    one: [7.069, 5.969, 5.975, 6.997, 6.000, 5.966],
    unit: 'GEdit原始分数', table: '表3',
  },
}
export function imageQuality(task, calls) {
  if (!Object.hasOwn(quality, task) || ![1, 6].includes(calls)) throw new RangeError('quality preset')
  const data = quality[task], values = calls === 6 ? data.six : data.one
  return { calls: data.calls, unit: data.unit, table: data.table,
    rows: data.labels.map((label, i) => ({ label, baseline: data.baseline[i], current: values[i], change: values[i] - data.baseline[i] })) }
}
