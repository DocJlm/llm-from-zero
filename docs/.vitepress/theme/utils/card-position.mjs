// Verified local Qwen3-0.6B offsets (tokenizers 0.22.1) for the five specific orders in 1409.
// The question starts at token 343. None of the three shortened prefixes reaches it.
const offsets = [56,121,175,235,290]
export const cuts = [104,224,320,null]
export function cardPosition(position,thinking,cut) {
  if (!Number.isInteger(position) || position<1 || position>5 || typeof thinking!=='boolean' || !cuts.includes(cut))
    throw new RangeError('Only the recorded card experiment is available')
  const n = thinking ? 381 : 385
  const start = offsets[position-1]
  const end = start+49
  const length = cut ?? n
  const kept = Math.max(0,Math.min(length,end)-start)
  const order = ['D1','D2','D3','D4']
  order.splice(position-1,0,'C01')
  return {
    order,n,start,end,length,kept,
    status:kept===49?'完整':kept?'只剩一部分':'没有读到',
    question:length===n?'完整':'没有读到'
  }
}
