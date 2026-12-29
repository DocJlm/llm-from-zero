// Only the eight text positions in Lab23, with an input-only BOS.
export const sequence = ['BOS','我','学','AI','。','你','用','AI','。']
export const strides = [1,3,4]
export function windowTarget(stride, position) {
  if (!strides.includes(stride) || !Number.isInteger(position) || position<1 || position>8)
    throw new RangeError('Choose one of the recorded targets')
  const rows = []
  // One label per newly exposed position. The first slot in a window has no predictor.
  for (let begin=0, prev=0; prev<sequence.length; begin+=stride) {
    const end = Math.min(begin+4,sequence.length)
    for (let i=Math.max(1,prev); i<end; i++) {
      const context = sequence.slice(begin,i)
      // The two full-coverage reports differ only at position four in their losses.
      const p = [null,.65,.60,.75,context.includes('我') ? .90 : .40,.03,.25,.75,.40][i]
      rows.push({ position:i, context, nll:context.length ? -Math.log(p) : null })
    }
    prev = end
  }
  const chosen = rows[position-1]
  const valid = rows.filter(row=>row.nll!==null)
  const total = valid.reduce((s,row)=>s+row.nll,0)
  const bytes = new TextEncoder().encode(sequence.slice(1).join('')).length
  return {
    target:sequence[position], context:chosen.context.join('、') || '无前一格',
    loss:chosen.nll===null ? '漏计' : chosen.nll.toFixed(6),
    targets:valid.length, ppl:Math.exp(total/valid.length).toFixed(6),
    bpb:valid.length===8 ? (total/(bytes*Math.LN2)).toFixed(6) : '不报告'
  }
}
