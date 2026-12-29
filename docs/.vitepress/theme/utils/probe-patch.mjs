const ratios = ['0','1/6','1/3','1/2','2/3','5/6','1']
export function patchState(values) {
  if (!Array.isArray(values) || values.length!==3 || !Array.from(values).every(v=>[-1,0,1].includes(v)))
    throw new RangeError('Select three recorded coordinates')
  const [a,b,c] = values
  const delta = 2*a+b
  return {
    delta, change:delta+3, recovery:ratios[delta+3],
    leader:delta===0?'平局':delta>0?'A':'B',
    natural:a===b && a!==0 && c!==0,
    reference:a===1 && b===1 && c===1
  }
}
