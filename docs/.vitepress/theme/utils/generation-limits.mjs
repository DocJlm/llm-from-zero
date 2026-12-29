// Match the two generated sequences by the registry ID, never by text prefix.
export const eos=49279
export const transitions=['both','extended','capped']
export function compareLimits(row,ids) {
  const pair=ids[row.id]
  for(const limit of [16,64]){
    const tokens=pair?.[limit]
    const entry=row.outputs[limit]
    if(!Array.isArray(tokens)||!tokens.length||tokens.length>limit||
        tokens.length!==entry.tokens||tokens.some(i=>!Number.isInteger(i)||i<0))
      throw new Error('invalid token count or ID')
    const ended=tokens.at(-1)===eos
    if(tokens.slice(0,-1).includes(eos)||(!ended&&tokens.length!==limit)||
        entry.finish!==(ended?'eos':'length')||(!ended&&entry.state!=='length')||
        (ended&&!['invalid','ok'].includes(entry.state)))
      throw new Error('invalid termination')
  }
  if(pair[16].some((v,i)=>pair[64][i]!==v))throw new Error('prefix mismatch')
  const kind=row.outputs[16].finish==='eos'?'both':row.outputs[64].finish==='eos'?'extended':'capped'
  return {kind,shared:pair[16].length,added:pair[64].length-pair[16].length,ids:pair}
}
export function transitionsFor(rows,ids){
  if(rows.length!==new Set(rows.map(v=>v.id)).size||Object.keys(ids).length!==rows.length)
    throw new Error('inconsistent registry')
  const result={both:[],extended:[],capped:[]}
  for(const r of rows)result[compareLimits(r,ids).kind].push(r.id)
  return result
}
