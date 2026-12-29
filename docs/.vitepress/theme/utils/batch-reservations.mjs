// Three fixed requests. A locked cohort can release a reservation on completion
// even though the vacant processing slot is unavailable until its peer is done.
const requests = [
  { id:'A', prompt:2, outputs:4, arrival:1 },
  { id:'B', prompt:3, outputs:1, arrival:1 },
  { id:'C', prompt:4, outputs:2, arrival:2 }
]

export function reservationRounds(mode, capacity) {
  if(!['continuous','locked'].includes(mode) || ![10,12].includes(capacity))
    throw new RangeError('请选择本例的接纳规则和容量')
  const counts = requests.map(()=>0)
  const frames = []
  let reserved = 0
  while(counts.some((n,i)=>n<requests[i].outputs)) {
    const round = frames.length+1
    const before = reserved
    let added = 0, freed = 0, wait = ''
    const active = requests.filter((r,i)=>counts[i]>0 && counts[i]<r.outputs)
    const locked = mode==='locked' && active.length>0
    const selected = [...active]
    for(const [i,r] of requests.entries()) {
      if(counts[i] || r.arrival>round) continue
      if(locked) { wait='整批还没结束'; break }
      if(selected.length===2) { wait='本轮请求数已满'; break }
      const amount=r.prompt+r.outputs
      if(before+added+amount>capacity) { wait='还差 '+(before+added+amount-capacity)+' 个预留槽'; break }
      selected.push(r)
      added+=amount
    }
    if(!selected.length) throw new Error('没有可执行的请求')
    const offsets=[0]
    const rows=requests.map((r,i)=>{
      const chosen=selected.includes(r)
      const input=chosen ? (counts[i]===0 ? r.prompt : 1) : 0
      if(chosen) {
        counts[i]++
        offsets.push(offsets.at(-1)+input)
        if(counts[i]===r.outputs) freed+=r.prompt+r.outputs
      }
      const done=counts[i]===r.outputs
      return {id:r.id,input,output:counts[i],cached:counts[i]?r.prompt+counts[i]-1:0,
        status:chosen ? (done?'本轮完成':'本轮生成') : done?'已完成':r.arrival>round?'尚未到达':'等待'}
    })
    reserved=before+added-freed
    frames.push({before,added,freed,reserved,offsets,rows,wait})
  }
  return frames
}
