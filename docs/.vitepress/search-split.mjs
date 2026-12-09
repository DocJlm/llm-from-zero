// Keep the order from MiniSearch's serialized prefix tree. A run of the
// same initial stays together, even when that run alone exceeds the target.
import { createHash } from 'node:crypto'

export function splitPostings({ rows, ...header }, emit, target = 64 * 1024) {
  const parts = []
  let start = 0, size = 2, initials = new Set()
  function flush(end) {
    const source = JSON.stringify(rows.slice(start, end))
    const digest = createHash('sha256').update(source).digest()
    const fileName = 'assets/search/' + digest.toString('hex').slice(0, 32) + '.json'
    emit({ type: 'asset', fileName, source })
    parts.push({ fileName, integrity: 'sha256-' + digest.toString('base64'),
      initials: [...initials].join(''), count: end - start })
    start = end
    size = 2
    initials = new Set()
  }
  for (let i = 0; i < rows.length; ) {
    const first = rows[i][0][0]
    let end = i, bytes = 0
    while (end < rows.length && rows[end][0][0] === first) {
      bytes += Buffer.byteLength(JSON.stringify(rows[end++])) + 1
    }
    if (start < i && size + bytes > target) flush(i)
    initials.add(first)
    size += bytes
    i = end
  }
  if (start < rows.length) flush(rows.length)
  return { ...header, parts }
}
