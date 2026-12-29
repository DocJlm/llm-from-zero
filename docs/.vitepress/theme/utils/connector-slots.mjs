// The two-image inference prompts share a token layout. The lab verifies
// these three short non-image spans against the four processor records.
export const ids = ['red_circle_center','blue_square_center']
const prefix = [1,3148,1001,29901,29871]
const separator = [29871,13]
const suffix = [29871,13,4002,29581,278,937,1967,29892,769,278,1473,1967,29889,319,1799,9047,13566,29901]
const text = [prefix,separator,suffix]
export const length = 1177
export const edges = [4,5,580,581,582,583,1158,1159]

export function locate(record,position){
  if(!Number.isInteger(position)||position<0||position>=length)throw new RangeError('position')
  const {span_starts:starts,span_ends_exclusive:ends,image_order:order,slot_mean_abs_differences:diff}=record
  if(starts.length!==2||ends.length!==2||ids.some(id=>!order.includes(id))||
    starts[0]!==prefix.length||starts[1]-ends[0]!==separator.length||length-ends[1]!==suffix.length||
    starts.some((start,i)=>ends[i]-start!==576))throw new Error('unexpected prompt layout')
  const slot=starts.findIndex((start,i)=>start<=position&&position<ends[i])
  if(slot<0){
    const span=ends.filter(end=>position>=end).length
    return {slot,token:text[span][position-(span===0?0:ends[span-1])]}
  }
  // The source columns follow message order. Display red then blue in both orders.
  const distances=ids.map(id=>diff[slot][order.indexOf(id)])
  const patch=position-starts[slot]
  return {slot,token:32000,patch,row:Math.floor(patch/24),column:patch%24,
    id:order[slot],distances}
}
