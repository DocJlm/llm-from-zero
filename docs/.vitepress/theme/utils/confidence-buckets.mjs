// Fixed authored observations in 1408. Scores are tenths, so boundary decisions are exact.
export const answers = [[1,0],[2,1],[4,0],[4,1],[6,0],[6,1],[8,1],[9,1]]
export const partitions = [1,2,4,5,10]
export function buckets(count) {
  if (!partitions.includes(count)) throw new RangeError('Choose a listed partition')
  const groups=Array.from({length:count},(_,i)=>({
    span:'['+i/count+', '+(i+1)/count+(i===count-1?']':')'), n:0, tenths:0, passed:0
  }))
  for (const [p,y] of answers) {
    const b=groups[Math.min(count-1,Math.floor(p*count/10))]
    b.n++
    b.tenths+=p
    b.passed+=y
  }
  const gap=groups.reduce((sum,b)=>sum+Math.abs(10*b.passed-b.tenths),0)
  return { ece:gap/(10*answers.length), rows:groups.map(b=>({
    span:b.span,n:b.n, p:b.n?b.tenths/(10*b.n):null, rate:b.n?b.passed/b.n:null
  })) }
}

export function accept(p,threshold,strict) {
  if (![p,threshold].every(x=>Number.isInteger(x)&&x>=0&&x<=10) || typeof strict!=='boolean')
    throw new RangeError('Expected scores and threshold in tenths')
  return strict ? p>threshold : p>=threshold
}
