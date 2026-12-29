// Only the dense 2 × 2 × 2 layout from §7; EP=PP=1.
export function rankGroup(rank,axis) {
  const fixed = {TP:[1,2],CP:[0,2],DP:[0,1],'DP+CP':[0]}[axis]
  if (!Number.isInteger(rank) || rank<0 || rank>=8 || !Array.isArray(fixed)) throw new RangeError('请选择有效的进程和组')
  const coords = n => [n%2,Math.floor(n/2)%2,Math.floor(n/4)]
  const here = coords(rank)
  const members = []
  for(let r=0;r<8;r++){
    const values=coords(r)
    if(fixed.every(i=>here[i]===values[i]))members.push(r)
  }
  return {here,members,fixed}
}
