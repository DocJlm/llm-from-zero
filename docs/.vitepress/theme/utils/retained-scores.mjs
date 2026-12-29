export function mergeDetail(cards,keep,scale,coordinate) {
  const card=cards.find(c=>c.keep===keep && c.scale===scale)
  if (!card || !Number.isInteger(coordinate) || !card.cols[coordinate]) throw new RangeError('未知的合并参数')
  const col=card.cols[coordinate]
  const sign=v=>v==='0'?0:v.startsWith('-')?-1:1
  const rows=col.values.map((value,i)=>({
    name:'abc'[i],value,used:sign(value)*sign(col.mass)>0
  }))
  if(rows.filter(r=>r.used).length!==col.n) throw new Error('同号项数量不一致')
  return { card, col, rows }
}

export function probeDetail(probe,split,stop,index) {
  const record=probe.find(v=>v.split===split&&v.stop===stop)
  if (!record || !Number.isInteger(index) || index < -1 || index >= record.docs.length) throw new RangeError('未知的旧笔记或模型')
  const row=index===-1?record:record.docs[index]
  if (row.better+row.worse+row.same!==row.count || row.count<=0) throw new Error('预测位置数不一致')
  return {record,row}
}
