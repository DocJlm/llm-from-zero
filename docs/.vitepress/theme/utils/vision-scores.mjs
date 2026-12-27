// Number of conversations of exactly 1, 2, 3, 4 turns in MM-MT-Bench revision 0d94c4e.
// Recounted in research/first-edition-review/vision-denominators-20261228.py.
export const groups = [
  { key: 'diagrams', name: '示意图', lengths: [13, 5, 1, 1] },
  { key: 'charts', name: '图表', lengths: [15, 3, 3, 0] },
  { key: 'tables', name: '表格', lengths: [19, 5, 0, 0] },
  { key: 'pdf_pages', name: 'PDF 页', lengths: [17, 2, 0, 0] },
  { key: 'misc', name: '其他', lengths: [5, 3, 0, 0] }
]
const sum = xs => xs.reduce((a,b) => a+b,0)
export const counts = groups.map(({lengths}) => lengths.map((_,i) => sum(lengths.slice(i))))
export const byTurn = counts[0].map((_,i) => sum(counts.map(row => row[i])))
const total = sum(byTurn)
const bins = groups.length + byTurn.length

// Raise one grade by one. If requested, offset it with the first response of the same conversation.
export function gradeChange(category, turn, transfer = false) {
  if (!Number.isInteger(category) || !Number.isInteger(turn) || !counts[category]?.[turn-1]) {
    throw new RangeError('No such response in this category')
  }
  if (transfer && turn === 1) throw new RangeError('Choose a later response')
  const categorySize = sum(counts[category])
  const turnSize = byTurn[turn-1]
  const categoryDelta = transfer ? 0 : 1 / categorySize
  const turnDelta = 1 / turnSize - (transfer ? 1 / byTurn[0] : 0)
  return { categorySize, turnSize, total, bins, count: counts[category][turn-1],
    micro: transfer ? 0 : 1/total, macro: (categoryDelta+turnDelta)/bins }
}

// Fixed box android_studio_macos_63. Integer hundredths of pixels keep half-up ties exact.
export const target = [484,262,498,274]
export const size = [3840,2160]
export function pointAfterRounding(percent, digit) {
  if (!Number.isInteger(percent) || percent < 0 || percent > 50 || ![0,1].includes(digit)) {
    throw new RangeError('Choose 0–50% and 0 or 1 decimal place')
  }
  const grid = digit === 0 ? 1000 : 10000
  const axes = size.map((pixels,i) => {
    const lower = target[i], upper = target[i+2]
    const hundredths = 100*lower + (upper-lower)*percent
    const tick = Math.floor((hundredths*grid + 50*pixels)/(100*pixels))
    return { start: hundredths/100, saved: tick/(grid/1000), end: tick*pixels/grid,
      inside: lower*grid <= tick*pixels && tick*pixels <= upper*grid }
  })
  return { x: axes[0], y: axes[1], hit: axes.every(a => a.inside) }
}
