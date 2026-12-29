export function coordinateName(j) {
  if (!Number.isInteger(j) || j<0 || j>=54) throw new RangeError('有效编号为 0 至 53')
  if (j>=48) return 'head.bias['+(j-48)+']'
  const name = j < 24 ? 'embedding.weight' : 'head.weight'
  return name+'['+Math.floor((j%24)/4)+','+(j%4)+']'
}

export function coordinateValues(record, label, j) {
  const name = coordinateName(j)
  if (label !== 'A' && label !== 'B') throw new RangeError('未知的更新案例')
  const {before, initial, first, sync, reference, updated, expected} = record[label][j]
  const rows = [before, initial, first, sync, updated]
  return {name,rows,reference,expected,delta:Math.abs(sync[1]-reference)}
}
