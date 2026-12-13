// Evaluate the classroom fixture by extending a frontier one step at a time.
export function tracePlaces(graph, { join, hops, require, missing }) {
  if (!['name', 'id'].includes(join) || ![2, 3].includes(hops)
    || typeof require !== 'boolean' || typeof missing !== 'boolean') throw new RangeError('设置超出本例范围')
  const { rows, names, start, places } = graph
  const edges = rows.filter(([id]) => !(missing && id === '03'))
  let pending = [{ end: start, steps: [], continuous: true }]
  const candidates = []
  for (let depth = 1; depth <= hops; depth++) {
    const next = []
    for (const path of pending) {
      for (const edge of edges) {
        const [, from, kind, to] = edge
        const matches = join === 'name' ? names[path.end] === names[from] : path.end === from
        if (!matches) continue
        const continuous = path.continuous && path.end === from
        const steps = [...path.steps, edge]
        if (!places.includes(to)) {
          next.push({ end: to, steps, continuous })
          continue
        }
        const classroom = kind === '上课地点'
        if (require && !classroom) continue
        const support = continuous && steps.length === 2 && steps[0][2] === '开设' && classroom
        const links = edges.filter(row => row[3] === to).length
        candidates.push({ rows: steps.map(row => row[0]), place: to, score: links + Number(classroom),
          continuous, supported: support })
      }
    }
    pending = next
  }
  candidates.sort((a, b) => b.score - a.score || a.rows.join().localeCompare(b.rows.join()))
  const top = candidates.filter(row => row.score === candidates[0].score)
  const verified = new Set(top.filter(row => row.supported).map(row => row.place))
  return { join, hops, require, missing, candidates, delivered: top.map(row => row.place),
    answer: verified.size === 1 ? names[[...verified][0]] : '资料不足' }
}
