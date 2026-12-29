// Lab70's five queries and seven keys. A step is one row of one key block.
const Q = [[0,0],[1,0],[0,1],[1,-1],[-1,1]]
const K = [[1,0],[0,1],[1,1],[-1,0],[0,-1],[1,-1],[-1,1]]
const V = [[2,0],[0,2],[2,2],[-2,0],[0,-2],[1,3],[3,1]]
const queryPosition = [0,1,2,4,6]
const keyDocument = [0,0,0,1,1,1,1]
const queryDocument = [0,0,1,1,1]

export function attentionSteps(i, mode) {
  if (!Number.isInteger(i) || i<0 || i>=5 || !['wide','reverse','narrow'].includes(mode))
    throw new RangeError('请选择给定的行号与分块方式')
  const width = mode==='narrow' ? 2 : 3
  const chunks = []
  for (let j=0; j<K.length; j+=width) chunks.push(K.slice(j,j+width).map((_,k)=>k+j))
  if (mode==='reverse') chunks.reverse()
  let state = null
  return chunks.map(keys => {
    const use = keys.filter(j=>j!==5 && keyDocument[j]===queryDocument[i] && j<=queryPosition[i])
    let alpha = null, beta = null
    if (use.length) {
      const scores = use.map(j=>(Q[i][0]*K[j][0]+Q[i][1]*K[j][1])/Math.sqrt(2))
      const peak = Math.max(...scores)
      const weights = scores.map(x=>Math.exp(x-peak))
      const ell = weights.reduce((a,b)=>a+b,0)
      const u = [0,1].map(d=>weights.reduce((v,w,k)=>v+w*V[use[k]][d],0))
      if (!state) state = {m:peak,ell,u}
      else {
        const m = Math.max(state.m,peak)
        alpha = Math.exp(state.m-m)
        beta = Math.exp(peak-m)
        state = {m,ell:alpha*state.ell+beta*ell,u:u.map((v,d)=>alpha*state.u[d]+beta*v)}
      }
    }
    return {keys,use,alpha,beta,state,output:state ? state.u.map(v=>v/state.ell) : null}
  })
}
