// Build the model's legal inputs first. The existence of a loss target is a separate question.
export function futureCell(data, mode, line, pos, offset) {
  if (!['parallel','sequential'].includes(mode) || ![0,1].includes(line) ||
      !Number.isInteger(pos) || pos < 0 || pos >= 8 || ![1,2,3].includes(offset)) {
    throw new RangeError('Outside the Lab49 example')
  }
  const ids = data.tokens[line]
  const docs = data.docs[line]
  const doc = docs[pos]
  const stop = pos + offset
  const eligible = i => i < ids.length && docs[i] === doc && doc !== -1
  const teacher = []
  let active = eligible(pos)
  for (let j = pos + 1; j < stop && active; j++) {
    if (mode === 'sequential') {
      if (eligible(j)) teacher.push(j)
      else active = false
    }
  }
  const target = eligible(stop) ? stop : null
  const roles = ids.map((_, j) => {
    if (j === target) return 'target'
    if (j === pos) return 'anchor'
    if (teacher.includes(j)) return 'teacher'
    return 'other'
  })
  return {
    active, target, teacher, roles,
    coefficient: target === null ? 0 : (offset === 1 ? 1 : data.auxWeight / 2) / data.counts[offset - 1]
  }
}
