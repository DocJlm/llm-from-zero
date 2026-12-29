// Lab69, M group. Logical lanes, not hardware execution order.
export function tileOwner(p) {
  if (!Number.isInteger(p) || p<0 || p>=6) throw new RangeError('program 编号应为 0 到 5')
  const first = 2 * Math.floor(p/4)
  const height = Math.min(3-first,2)
  const local = p % 4
  const row = first + local % height
  const col = Math.floor(local/height)
  const lanes = Array.from({length:8},(_,index) => {
    const i = row*2 + Math.floor(index/4)
    const j = col*4 + index%4
    const a = i%5, b = j%7
    const terms = [0,1,2].map(k => (a+1)*(k+1)*(k+1)*(b-3))
    const value = terms[0]+terms[1]+terms[2]
    return {i,j,a,b,terms,value,wrong:value+terms[0],write:i<5 && j<7}
  })
  return {row,col,height,lanes}
}
