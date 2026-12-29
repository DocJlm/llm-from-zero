// Read half-open ranges from Lab75. No scheduling or network simulation.
export function liveSlots(rows, time) {
  if (!Number.isInteger(time) || time<0 || time>Math.max(...rows.flat().map(pair=>pair[1])))
    throw new RangeError('时刻应在当前窗口内')
  const stages=rows.map((intervals,i)=>{
    const active=[]
    intervals.forEach(([start,end],m)=>{
      if (start<=time && time<end) active.push(m)
    })
    return { active, bytes:active.length*[64,48,32,16][i] }
  })
  return { stages,total:stages.reduce((n,row)=>n+row.bytes,0) }
}
