// One turn tokenized with the two SmolLM3 templates. Positions 0–16 are shared context.
const role = [
  [128011, '开头'], [78191, '助手'], [198, '换行']
]
const empty = [
  [128002, '起标记'], [271, '双换行'], [128003, '止标记'], [198, '换行']
]
const reply = [[19, '4'], [128012, '结束'], [198, '换行']]

export function assistantTargets({ later, thinking, erase }) {
  const prefix = thinking ? role : [...role, ...empty]
  const cells = [...prefix, ...reply].map(([id, name], j) => {
    const position = j + 17
    const active = !later || j >= prefix.length
    const lost = erase && id === 128012
    return { id, name, position, active, lost, counted: active && !lost }
  })
  return {
    cells,
    total: cells.length + 17,
    targets: cells.filter(c => c.counted).map(c => c.position),
    answer: prefix.length + 17
  }
}
