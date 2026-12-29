const GiB = 2 ** 30
export function residentKV(concurrency, capacity) {
  if (![8, 16, 32].includes(concurrency) || ![2048, 3072, 4096].includes(capacity)) {
    throw new RangeError('请选择题中给出的并发和缓存容量')
  }
  const weights = (16 + 2 + 2) * 1e9
  const cache = 2 * 24 * 4 * 128 * 2 * concurrency * capacity
  const total = weights + cache
  return { weights, cache, total, remaining: 24 * GiB - total }
}
export const gib = bytes => (bytes / GiB).toFixed(3)
