// Each grid is row-major. The four categories partition all 64 latent positions.
export function compareCodes(grids, code) {
  const valid = v => Number.isInteger(v) && v >= 0 && v < 64
  if (!valid(code) || grids.length !== 2 || grids.some(g =>
    g.length !== 8 || g.some(row => row.length !== 8 || !row.every(valid)))) {
    throw new RangeError('Expected two 8 by 8 grids of VQ codes in [0,63]')
  }
  const counts = [0, 0, 0, 0]
  const cells = grids[0].flatMap((row,y) => row.map((a,x) => {
    const b = grids[1][y][x]
    const kind = Number(a === code) + 2 * Number(b === code)
    counts[kind]++
    return { a,b,x,y,kind }
  }))
  return { cells, counts, first: counts[1]+counts[3], second: counts[2]+counts[3] }
}
