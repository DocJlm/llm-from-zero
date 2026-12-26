// One output position always refers to a group of consecutive numbers.
// Under NHW the group is a grayscale row, not a color pixel.
export function flipGroups(samples, mode, alpha) {
  if (!['one', 'raw', 'batch'].includes(mode)) throw new RangeError('Select an input layout')
  const h = samples.length
  const w = samples[0].length
  const c = alpha ? 4 : 3
  const raw = mode === 'raw'
  const shape = mode === 'batch' ? [1, h, w, c] : [h, w, c]
  const groups = samples.flatMap((row, y) => row.map((_, x) => {
    const from = raw ? x : w - 1 - x
    const channels = [...row[from]]
    if (alpha) channels.push(255)
    const values = raw ? channels.slice().reverse() : channels
    return { x, y, from, number: y * w + from + 1, channels, values }
  }))
  return { shape, width: raw ? c : w, count: raw ? h : 1, groups }
}
