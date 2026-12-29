const head = '{"batch_status":"'
const valid = new Set([head+'unknown"}',head+'known"}'])
export const fragments = Object.freeze(['unknown"}','known"}','banana"}'])
const weights = [3,2,5]

// All three fragments include the closing quote and brace.
// For this finite language a resulting string must already be complete.
export function maskSuffixes(prefix,topOne=false) {
  if (!['','un','k'].includes(prefix) || typeof topOne!=='boolean') throw new RangeError('教学前缀无效')
  const rows=fragments.map((fragment,i)=>{
    const text=head+prefix+fragment
    const grammatical=valid.has(text)
    const kept=!topOne || weights[i]===Math.max(...weights)
    return {fragment, text, prior:weights[i]/10, grammatical, kept, accepted:grammatical && kept}
  })
  const total=rows.reduce((z,row,i)=>z+(row.accepted?weights[i]:0),0)
  return {
    partial:head+prefix, mass:total/10,
    rows:rows.map((row,i)=>({...row, probability:total?(row.accepted?weights[i]/total:0):null}))
  }
}
