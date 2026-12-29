// Distribute the legal lists by the last nonnegative value that survived.
// index 0 means no value has been kept yet. Indices 1 to 4 mean 0 to 3.
export function filterCoverage(length) {
  if (!Number.isInteger(length) || length<0 || length>8) throw new RangeError('Length outside the contract')
  let counts = [1,0,0,0,0]
  for (let step=0;step<length;step++) {
    const next = counts.map(count => 3*count)
    for (let last=0;last<5;last++) {
      for (let larger=last+1;larger<5;larger++) next[larger] += counts[last]
    }
    counts = next
  }
  const legal = 7**length
  const noZero = 6**length
  const increasing = counts.reduce((x,y)=>x+y,0)
  return { legal, noZero, increasing }
}
