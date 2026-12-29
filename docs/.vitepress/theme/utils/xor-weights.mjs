// Row inputs use X @ W. Doubling column two halves its outgoing weight.
export function xorWeights(doubled, transposed) {
  if (typeof doubled !== 'boolean' || typeof transposed !== 'boolean') {
    throw new TypeError('请指定第二列与矩阵方向')
  }
  const k = doubled ? 2 : 1
  const W = transposed ? [[1, -1], [-k, k]] : [[1, -k], [-1, k]]
  const out = [2, 2/k]
  const rows = [[0,0],[1,0],[0,1],[1,1]].map(([a,b])=>{
    const raw = out.map((_,j)=>0 + a*W[0][j] + b*W[1][j]) // Display signed zeros uniformly.
    const hidden = raw.map(x=>Math.max(0,x))
    const z = hidden[0]*out[0] + hidden[1]*out[1] - 1
    return {input:[a,b],raw,hidden,z,correct:(z>=0)===(a!==b)}
  })
  return {W,out,rows}
}
