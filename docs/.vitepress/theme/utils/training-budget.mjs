const MiB = 2 ** 20
const stepBytes = 16 * 4
const weights = 4 * MiB
export const capacities = [15 * MiB, 15 * MiB + stepBytes, 22 * MiB, 24 * MiB, 27 * MiB]
export const limits = [
  { unit: '秒', max: 11 }, { unit: '设备秒', max: 15 },
  { unit: '设备秒', max: 18 }, { unit: '设备秒', max: 20 }
]

// 同一批 40960 个有效目标。时间由题面给出。
const plans = [
  ['A', 1, 12, weights * 4 + 10 * MiB],
  ['B', 2, 8, weights * 4 + 6 * MiB],
  ['C', 2, 10, weights * 2 + 6 * MiB + weights / 4]
]

export function formatBytes(value) {
  const whole = Math.floor(value / MiB)
  const extra = value % MiB
  if (extra > MiB/2) return (whole+1)+' MiB − '+(MiB-extra)+' B'
  return [whole && whole+' MiB', extra && extra+' B'].filter(Boolean).join(' + ') || '0 B'
}

export function trainingBudget(capacityIndex, limitIndex) {
  if (!Number.isInteger(capacityIndex) || !Number.isInteger(limitIndex)
      || !capacities[capacityIndex] || !limits[limitIndex]) throw new RangeError('请选择题目给出的预算')
  const limit = limits[limitIndex]
  const rows = plans.map(([name, count, seconds, bytes]) => {
    const margin = capacities[capacityIndex] - (bytes + stepBytes)
    const time = limit.unit === '秒' ? seconds : seconds * count
    const fits = margin >= 0 && time <= limit.max
    return { name, seconds, margin, time, fits }
  })
  const eligible = rows.filter(r => r.fits).sort((a,b) => a.seconds - b.seconds)
  return { rows, fastest: eligible[0]?.name ?? null }
}
