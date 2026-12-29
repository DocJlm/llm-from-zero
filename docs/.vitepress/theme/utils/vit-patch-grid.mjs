export function locate(grid,layer,y,x) {
  const {rows,cols,layers}=grid
  const line=layers[layer]
  if(![x,y].every(Number.isInteger)||x<0||y<0||x>=cols||y>=rows||!Array.isArray(line)||line.length!==rows*cols+1)
    throw new RangeError('坐标或层号不在记录内')
  const patch=y*cols+x
  const values=line.slice(1)
  return {
    patch, position:patch+1, value:line[patch+1], self:line[0],
    sum:values.reduce((a,b)=>a+b,0), length:line.length,
    x:[16*x,16*(x+1)],y:[16*y,16*(y+1)]
  }
}
export function intensity(value) {
  if(!Number.isFinite(value)||value<0||value>1) throw new RangeError('概率必须落在 0 到 1 之间')
  // Math.log1p can differ by an ulp between the build and the browser.
  // Quantize only the SVG opacity. The probability readout retains its own precision.
  return Number(Math.min(1,Math.log1p(value*10000)/Math.log1p(1000)).toFixed(6))
}
export function atFraction(f,size) {
  if (!Number.isFinite(f)||!Number.isInteger(size)||size<=0) throw new RangeError('无效网格')
  return Math.max(0,Math.min(size-1,Math.floor(f*size)))
}
