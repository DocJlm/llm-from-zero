// Lab77 W and the two saved inputs, followed by the additional chapter example.
// All original and reconstructed weights are integer multiples of 1/28.
const original = [[7,14,-21,28],[56,-112,168,-224]]
const inputs = [[1,1,1,1],[1,0,-1,0],[2,2,-2,5]]
export const samples = Object.freeze(['全 1','首减三','新增反例'])

const gcd = (a,b) => b===0 ? a : gcd(b,a%b)
function fraction(n) {
  const g = gcd(Math.abs(n),28)
  return g===28 ? String(n/28) : (n/g)+'/'+(28/g)
}

function roundEven(n,d) {
  const lo = Math.floor(n/d)
  const r = 2*(n-lo*d)
  return (r<d || (r===d && lo%2===0)) ? lo : lo+1
}

export function compareOutputs(sample,row) {
  if(!Number.isInteger(sample) || !inputs[sample] || ![0,1].includes(row)) throw new RangeError('请选择输入和输出行')
  const w=original[row], x=inputs[sample]
  const base=w.reduce((s,n,i)=>s+n*x[i],0)
  const paths=[32, row===0 ? 4 : 32].map(step=>{
    const codes=w.map(n=>roundEven(n,step))
    const terms=codes.map((q,i)=>(q*step-w[i])*x[i])
    const error=terms.reduce((a,b)=>a+b,0)
    return { step:fraction(step), codes, terms, error:fraction(error), output:fraction(base+error) }
  })
  return { input:[...x], original:fraction(base), paths }
}
