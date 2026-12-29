// Each index below is a record ID for these three fixed teaching examples.
export const people = ['小林', '小周', '小陈']
const predicted = [7, 5, 4]
const observed = [8, 6, 4]

export function pairing(swapped, mode) {
  if (typeof swapped !== 'boolean' || !['broadcast','position','id'].includes(mode)) {
    throw new RangeError('请选择实测记录顺序和相减方式')
  }
  const ids = swapped ? [1, 0, 2] : [0, 1, 2]
  const columns = ids.map(id => ({ name: people[id], value: observed[id] }))
  const rows = predicted.map((value, i) => ({
    name: people[i], value,
    cells: ids.map((id, j) => ({
      difference: value - observed[id],
      same: id === i,
      selected: mode === 'broadcast' || (mode === 'id' ? id === i : i === j)
    }))
  }))
  const selected = rows.flatMap(row => row.cells.filter(x => x.selected))
  const squares = selected.map(x => x.difference ** 2)
  const total = squares.reduce((a, b) => a + b, 0)
  return {
    rows, columns, squares, total,
    shape: mode === 'broadcast' ? '(3, 3)' : '(3,)',
    mismatch: selected.filter(x => !x.same).length
  }
}
