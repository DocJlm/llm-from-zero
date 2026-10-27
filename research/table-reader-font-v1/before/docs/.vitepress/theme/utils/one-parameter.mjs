// A fully specified teaching problem, not measurements from a language model.
export const penData = Object.freeze([
  Object.freeze({ x: 1, y: 2 }),
  Object.freeze({ x: 2, y: 4 })
])

function finite(value, name) {
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    throw new TypeError(`${name}必须是有限数字。`)
  }
}

export function predict(weight, input) {
  finite(weight, '参数'); finite(input, '输入')
  const value = weight * input
  finite(value, '预测结果')
  return value
}

export function inspectWeight(weight, data = penData) {
  finite(weight, '参数')
  if (!Array.isArray(data) || data.length === 0) throw new TypeError('至少需要一个训练样本。')
  const rows = data.map(row => {
    if (!row || typeof row !== 'object') throw new TypeError('每个样本需要 x 和 y。')
    finite(row.x, '样本输入'); finite(row.y, '样本答案')
    const predicted = predict(weight, row.x)
    const error = predicted - row.y
    const squaredError = error ** 2
    finite(squaredError, '误差平方')
    return { ...row, predicted, error, squaredError }
  })
  const loss = rows.reduce((sum, row) => sum + row.squaredError, 0) / rows.length
  const gradient = rows.reduce((sum, row) => sum + 2 * row.x * row.error, 0) / rows.length
  finite(loss, '损失'); finite(gradient, '梯度')
  return { weight, rows, loss, gradient }
}

export function trainStep(weight, learningRate, data = penData) {
  finite(learningRate, '学习率')
  if (learningRate <= 0) throw new RangeError('学习率必须大于 0。')
  const before = inspectWeight(weight, data)
  const after = inspectWeight(weight - learningRate * before.gradient, data)
  return { before, after, learningRate }
}
