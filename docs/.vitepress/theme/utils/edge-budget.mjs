export const clubs = ['A', 'B', 'C']
export const schedules = {
  source: { name: '按起点排', edges: ['AB', 'AC', 'BA', 'BC', 'CA', 'CB'] },
  rounds: { name: '轮流分配', edges: ['AB', 'BC', 'CA', 'AC', 'BA', 'CB'] },
  pairs: { name: '成对保留', edges: ['AB', 'BA', 'BC', 'CB', 'CA', 'AC'] }
}

export function allocate(mode, budget) {
  if (!Object.hasOwn(schedules, mode) || !Number.isInteger(budget) || budget < 1 || budget > 6) {
    throw new RangeError('请选择一种分配方式和 1 到 6 之间的整数。')
  }
  const used = mode === 'pairs' ? budget - budget % 2 : budget
  const sorted = schedules[mode].edges
  const kept = sorted.slice(0, used)
  const destinations = clubs.map(club => kept.filter(s => s[0] === club).map(s => s[1]))
  const twoWay = kept.filter(s => s[0] < s[1] && kept.includes(s[1] + s[0])).length
  return {
    slots: sorted.map((edge, i) => ({ edge, active: i < used })),
    used, twoWay, oneWay: used - 2 * twoWay, destinations,
    covered: destinations.filter(row => row.length).length
  }
}
