// Differences B minus A, from the three authored source groups in section 3.3.
export const packets = [[1,0],[-1],[1,1,0]]
const sum = xs => xs.reduce((s,x) => s+x,0)
const divisor = (a,b) => b ? divisor(b,a%b) : a
function ratio(n,d) {
  const f = divisor(Math.abs(n),d)
  return f===d ? String(n/f) : (n/f)+'/'+(d/f)
}
export function compareDraw(ids) {
  if (!Array.isArray(ids) || ids.length!==3 || !Array.from(ids).every(i=>[1,2,3].includes(i)))
    throw new RangeError('Choose three groups with replacement')
  const bags = ids.map(i=>packets[i-1])
  const items = bags.flat()
  // All possible group means have denominator dividing six.
  const sixths = bags.map(bag => sum(bag)*(6/bag.length))
  return {
    differences:items.map(x=>x>0?'+1':String(x)).join('、'),
    count:items.length, total:sum(items), item:ratio(sum(items),items.length),
    means:sixths.map(v=>ratio(v,6)).join('、'), group:ratio(sum(sixths),18)
  }
}
