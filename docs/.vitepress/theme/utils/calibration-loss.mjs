// All candidate weights and all errors are in tenths until the final display.
const inputs = [
  [[1,1],[1,0]],
  [[1,-1],[1,0]],
  [[1,1],[1,-1]]
]
export const labels = Object.freeze(['同号','异号','两种都有'])

export function calibratedLoss(calibration,check) {
  if (![calibration,check].every(i=>Number.isInteger(i) && inputs[i])) throw new RangeError('未知的输入组')
  const set=inputs[calibration]
  const shift=-set.reduce((s,[a,b])=>s+a*b,0)/set.reduce((s,[,b])=>s+b*b,0)
  const current=3+shift
  const nearest=n=>5*Math.round(n/5)
  const evaluate=n=>{
    const errors=inputs[check].map(([a,b])=>a+(n-3)*b)
    return { weights:[0.5,n/10], errors:errors.map(x=>x/10), loss:errors.reduce((s,x)=>s+x*x,0)/100 }
  }
  const pairs=i=>inputs[i].map(x=>x.slice())
  return { fit:pairs(calibration), test:pairs(check), adjusted:current/10,
    paths:[evaluate(nearest(3)),evaluate(current),evaluate(nearest(current))] }
}
