// Lab73 uses eight bytes per logical slot. Column order: gathered parameters,
// child gradient, reduce-scatter input, root gradient.
const timeline = [
  ['只有分片',0,0,0,0],
  ['聚齐 root 参数',12,0,0,0],
  ['聚齐 child 参数做前向',16,0,0,0],
  ['释放 child 完整参数',12,0,0,0],
  ['再次聚齐 child 做反向',16,0,0,0],
  ['释放 child 完整参数',12,0,0,0],
  ['child 归约分片',12,2,4,0],
  ['留下 child 梯度片',12,2,0,0],
  ['释放 root 完整参数',0,2,0,0],
  ['root 归约分片',0,2,12,6],
  ['留下两份梯度片',0,2,0,6],
  ['更新后释放梯度',0,0,0,0]
]

export function shardLifetime(rank) {
  if (![0,1].includes(rank)) throw new RangeError('请选择进程 0 或 1')
  const active = rank===0 ? 8 : 5
  return timeline.map(([name,...temporary]) => {
    const slots = [8,active,active,...temporary]
    const bytes = slots.map(n=>n*8)
    return {name,slots,bytes,total:bytes.reduce((x,y)=>x+y,0)}
  })
}
