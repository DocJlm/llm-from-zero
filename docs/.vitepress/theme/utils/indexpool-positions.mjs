export function comparePositions(data, seed) {
  const { ids, prefixes, teacher, groups, hits } = data
  const expected = ids.length * prefixes.length
  const learned = groups[seed]
  if (![133, 134, 135].includes(seed) || !learned || new Set(ids).size !== 64 || ids.length !== 64 ||
      prefixes.join() !== '16,32,64,96,128' || [teacher, groups.uniform, learned].some(a => a.length !== expected))
    throw new Error('核对测试序列和查询数')
  const expand = (two, limit) => {
    unique(two, 2, limit / 4)
    return two.flatMap(g => [0, 1, 2, 3].map(i => 4 * g + i))
  }
  const rows = teacher.map((top, i) => {
    const prefix = prefixes[i % prefixes.length]
    unique(top, 8, prefix)
    const [uniform, gate] = [groups.uniform[i], learned[i]].map(cards => {
      const positions = expand(cards, prefix)
      return { cards, positions, found: top.filter(p => positions.includes(p)) }
    })
    const gained = gate.found.filter(p => !uniform.found.includes(p))
    const lost = uniform.found.filter(p => !gate.found.includes(p))
    return { id: ids[Math.floor(i / prefixes.length)], prefix, top, uniform, gate, gained, lost,
      delta: gained.length - lost.length }
  })
  const bySequence = ids.map((id, i) => {
    const probes = rows.slice(i * prefixes.length, (i + 1) * prefixes.length)
    return { id, probes, ...totals(probes) }
  })
  const queries = totals(rows)
  if (hits.uniform !== queries.before || hits[seed] !== queries.after) throw new Error('找回总数和原记录不符')
  const sequences = totals(bySequence)
  const swapped = rows.filter(row => !row.delta && row.gained.length).length
  const different = rows.filter(row => row.gained.length || row.lost.length).length
  return { bySequence, queries, sequences, swapped, different, denominator: expected * 8 }
}

function unique(values, length, limit) {
  if (values.length !== length || new Set(values).size !== length ||
      values.some(v => !Number.isInteger(v) || v < 0 || v >= limit)) throw new Error('位置重复或超出可见范围')
}

function totals(rows) {
  let before = 0, after = 0, gain = 0, loss = 0, up = 0, down = 0
  for (const row of rows) {
    before += row.uniform ? row.uniform.found.length : row.before
    after += row.gate ? row.gate.found.length : row.after
    if (row.delta > 0) { up++; gain += row.delta }
    if (row.delta < 0) { down++; loss -= row.delta }
  }
  return { before, after, gain, loss, delta: after - before, up, down, equal: rows.length - up - down }
}
