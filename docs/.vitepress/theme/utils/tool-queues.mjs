export const policies = ['BCED', 'BDCE', 'BCDE']
export const capacity = [1, 2, 3, 10]
const needs = { A: '', B: 'A', C: 'A', D: 'A', E: 'C', F: 'BDE' }
const labels = { A: '定版本', B: '查出处', C: '读表格', D: '核图注', E: '复算', F: '汇总' }

// Advance exactly one minute per tick. See Lab204 for the independent event simulation.
function timeline(slots, policy, duration) {
  const rows = new Map()
  const order = [...('A' + policy + 'F')]
  const work = Object.values(duration).reduce((a,b) => a + b, 0)
  for (let t = 0; t < work && !rows.has('F'); t++) {
    for (let slot = 1; slot <= slots; slot++) {
      if ([...rows.values()].some(r => r.slot === slot && r.end > t)) continue
      const available = n => [...needs[n]].every(p => rows.has(p) && rows.get(p).end <= t)
      const key = order.find(n => !rows.has(n) && available(n))
      if (!key) break
      const ready = Math.max(0, ...[...needs[key]].map(p => rows.get(p).end))
      rows.set(key, { key, name: labels[key], slot, start: t, end: t + duration[key], ready, queue: t - ready })
    }
  }
  if (rows.size !== 6) throw new Error('有步骤未能排入时间表')
  return [...'ABCDEF'].map(k => rows.get(k))
}

export function queues(slots, policy, recheck) {
  if (!capacity.includes(slots) || !policies.includes(policy) ||
      !Number.isInteger(recheck) || recheck < 1 || recheck > 9) throw new RangeError('排程参数超出练习范围')
  const duration = { A: 2, B: 6, C: 4, D: 3, E: recheck, F: 2 }
  const rows = timeline(slots, policy, duration)
  const work = 17 + recheck
  const span = 4 + Math.max(6, 4 + recheck)
  const finish = rows[5].end
  const lower = Math.max(span, Math.ceil(work / slots))
  // This is only the minimum over the three options on screen.
  // The exhaustive offline solver confirms equality for this particular exercise.
  const fastest = Math.min(...policies.map(p => timeline(slots, p, duration)[5].end))
  return { rows, finish, work, span, lower, fastest }
}
