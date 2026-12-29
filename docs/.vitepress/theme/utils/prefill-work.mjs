// The paper example in §5. Counts are for the whole batch, positions per sequence.
const B = 2, L = 2, width = 8, heads = 2, kv = 1, k = 4, v = 4, ff = 16, vocab = 32
const matrices = L * (width * (heads + kv) * (k + v) + 2 * width * ff)
const core = 2 * B * L * heads * (k + v)
const head = 2 * B * width * vocab
const payload = B * L * kv * (k + v) * 2
const triangle = n => n * (n + 1) / 2

export function prefillWork(prompt, outputs) {
  if (![4,6].includes(prompt) || !Number.isInteger(outputs) || outputs < 1 || outputs > 6)
    throw new RangeError('请选择题设的提示与输出长度')
  const length = prompt + outputs - 1
  let rows = 0, pairs = 0
  for (let i=prompt; i<=length; i++) {
    rows += i
    pairs += triangle(i)
  }
  const old = outputs === 1 ? 0 : length - 1
  return {
    old, length, total: length + 1,
    input: [length, length - old],
    current: [triangle(length), triangle(length) - triangle(old)],
    rows: [rows, length],
    linear: [rows, length].map(n => 2 * B * n * matrices),
    attention: [pairs, triangle(length)].map(n => n * core),
    head: head * outputs,
    bytes: payload * length
  }
}
