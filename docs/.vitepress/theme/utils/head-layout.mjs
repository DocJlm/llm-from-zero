// Two positions, two heads, two channels. Keep input coordinates with each pair.
export function headLayout(direct, changed) {
  const rows = [[0, 1, 2, 3], [changed ? 90 : 10, 11, 12, 13]]
  const groups = rows.flatMap((row, position) =>
    [0, 2].map(start => ({ position, values: row.slice(start, start + 2) })))
  const heads = [0, 1].map(h => [0, 1].map(t => groups[direct ? 2 * h + t : 2 * t + h]))
  return { rows, heads }
}
