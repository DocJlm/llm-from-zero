// Reproduce Lab105's minimum-edit script. Backtrack diagonally first,
// then try a deletion before considering an insertion.
export function alignWords(reference,hypothesis) {
  for(const words of [reference,hypothesis]){
    if(!Array.isArray(words)||!words.every(w=>typeof w==='string'&&w.length))
      throw new TypeError('expected a list of nonempty words')
  }
  let i=reference.length,j=hypothesis.length
  if((i+1)*(j+1)>1000000)throw new RangeError('alignment exceeds teaching matrix')
  const cost=Array.from({length:i+1},(_,r)=>Array.from({length:j+1},(_,c)=>r+c))
  for(let r=1;r<=i;r++)for(let c=1;c<=j;c++){
    cost[r][c]=Math.min(cost[r-1][c-1]+Number(reference[r-1]!==hypothesis[c-1]),cost[r-1][c]+1,cost[r][c-1]+1)
  }
  const distance=cost[i][j],script=[],N=i
  let S=0,D=0,I=0
  while(i||j){
    let op,ri=null,hj=null
    if(i&&j&&cost[i][j]===cost[i-1][j-1]+Number(reference[i-1]!==hypothesis[j-1])){
      ri=--i
      hj=--j
      op=reference[ri]===hypothesis[hj]?'equal':'substitute'
      if(op==='substitute')S++
    }else if(i&&cost[i][j]===cost[i-1][j]+1){
      op='delete'
      ri=--i
      D++
    }else{
      op='insert'
      hj=--j
      I++
    }
    script.push({op,ri,hj,ref:ri===null?null:reference[ri],hyp:hj===null?null:hypothesis[hj]})
  }
  return {script:script.reverse(),distance,N,S,D,I,wer:N?distance/N:null}
}
