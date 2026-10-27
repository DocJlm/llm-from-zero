export const scalarPresets = Object.freeze({
  hand: {label:'三步手算',q:[1,1,2],k:[1,2,1],v:[2,1,3]},
  signs: {label:'相反的写入',q:[1,1,1],k:[1,-1,1],v:[1,1,2]},
  longer: {label:'六步与尾块',q:[1,1,2,1,2,1],k:[1,2,1,-1,2,1],v:[2,1,3,2,-1,1]}
})

export function scalarTrace(preset='hand',decay=.5,blockSize=2) {
  if(!Object.hasOwn(scalarPresets,preset))throw new RangeError('unknown preset')
  if(typeof decay!=='number'||!Number.isFinite(decay)||decay<0||decay>1)throw new RangeError('decay must be0..1')
  if(!Number.isInteger(blockSize)||blockSize<1||blockSize>4)throw new RangeError('block size must be1..4')
  const {q,k,v}=scalarPresets[preset],states=[];let state=0
  for(let i=0;i<q.length;i++){state=decay*state+k[i]*v[i];states.push(state)}
  return q.map((query,i)=>{
    const start=Math.floor(i/blockSize)*blockSize,end=Math.min(start+blockSize,q.length),carry=start?states[start-1]:0
    const previous=query*decay**(i-start+1)*carry || 0
    let within=0;for(let j=start;j<=i;j++)within+=decay**(i-j)*query*k[j]*v[j]
    return {position:i+1,q:query,k:k[i],v:v[i],state:states[i],output:query*states[i],blockStart:start+1,blockEnd:end,carry,previous,within,
      premature:query*decay**(i-start+1)*states[end-1]+within}
  })
}

export const imageGrids=Object.freeze([[336,336],[336,672],[336,1008],[336,1344],[336,1680],[336,2016],
  [672,336],[672,672],[672,1008],[672,1344],[672,1680],[672,2016],
  [1008,336],[1008,672],[1008,1008],[1008,1344],[1008,1680],[1008,2016],
  [1344,336],[1344,672],[1344,1008],[1344,1344],[1680,336],[1680,672],[1680,1008],
  [2016,336],[2016,672],[2016,1008]])

export function imageTokenBudget(width,height) {
  if(![width,height].every(v=>Number.isInteger(v)&&v>=14&&v<=4096))throw new RangeError('width and height must be integers14..4096')
  let best=null,effective=-1,waste=Infinity
  for(const [w,h] of imageGrids){
    const scale=Math.min(w/width,h/height),area=Math.min(Math.floor(width*scale)*Math.floor(height*scale),width*height),unused=w*h-area
    if(area>effective||(area===effective&&unused<waste)){best=[w,h];effective=area;waste=unused}
  }
  const [gridWidth,gridHeight]=best,cols=gridWidth/14,rows=gridHeight/14
  let keptRows=rows,keptCols=cols
  if(width*rows>cols*height)keptRows=rows-2*Math.floor((rows-Math.floor(height*cols/width))/2)
  else keptCols=cols-2*Math.floor((cols-Math.floor(width*rows/height))/2)
  return {width,height,gridWidth,gridHeight,tileCols:gridWidth/336,tileRows:gridHeight/336,tiles:gridWidth*gridHeight/336**2+1,
    cols,rows,keptCols,keptRows,thumbnail:576,local:keptCols*keptRows,newlines:keptRows,tokens:576+(keptCols+1)*keptRows}
}
