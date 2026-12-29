export function nf4Budget(n, split = false) {
  if (!Number.isSafeInteger(n) || n < (split ? 2 : 1) || typeof split !== 'boolean') {
    throw new RangeError('需要每张矩阵的权重数都是正整数')
  }
  const lengths = split ? [Math.ceil(n / 2), Math.floor(n / 2)] : [n]
  const perMatrix = lengths.map(size => {
    const codes = Math.ceil(size / 2)
    const first = Math.ceil(size / 64)
    const second = Math.ceil(first / 256)
    return { size, codes, first, second }
  })
  const sum = key => perMatrix.reduce((n, r) => n + r[key], 0)
  const codes = sum('codes'), first = sum('first'), second = sum('second')
  const offset = 4 * lengths.length
  const plain = codes + 4 * first
  const double = codes + first + 4 * second + offset
  return { perMatrix, codes, first, second, plain, double, offset, saved: plain - double }
}
