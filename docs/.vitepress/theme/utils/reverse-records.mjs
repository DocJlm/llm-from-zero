export const examples = [
  ['四条', [8, 10, 6, 0]],
  ['把零分放在最前', [0, 10, 6, 8]],
  ['一条', [8]],
  ['空列表', []]
]

export const loops = [
  ['从末项到首项', 'len(records) - 1, -1, -1'],
  ['停在 0 之前', 'len(records) - 1, 0, -1'],
  ['从长度开始', 'len(records), 0, -1']
]

export function traceRecords(sample, loop) {
  const [, records] = examples[sample]
  const start = records.length - (loop === 2 ? 0 : 1)
  const stop = loop === 0 ? -1 : 0
  const visits = []
  let total = 0
  for (let index = start; index > stop; index--) {
    if (index >= records.length) {
      visits.push({ index, value: null, total, error: true })
      break
    }
    const value = records[index]
    total += value
    visits.push({ index, value, total, error: false })
  }
  return { records, start, stop, visits }
}
