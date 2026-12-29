const inputs = [[1,2,3,4],[10,20,30,40],[-1,-2,-3,-4],[5,6,7,8]]

export function ringChunk(chunk) {
  if (!Number.isInteger(chunk) || chunk < 0 || chunk > 3) throw new RangeError('请选择片段 0 至 3')
  const slots = inputs.map((row,rank)=>({value:row[chunk],from:[rank]}))
  const steps = []
  for (let i=0; i<6; i++) {
    const src = (chunk+i+1)%4
    const dst = (src+1)%4
    const packet = slots[src]
    const previous = slots[dst]
    const reduce = i<3
    slots[dst] = reduce ? {
      value:packet.value+previous.value,
      from:[...packet.from,...previous.from].sort((a,b)=>a-b)
    } : packet
    steps.push({src,dst,send:packet.value,old:previous.value,reduce,slots:[...slots]})
  }
  return steps
}
