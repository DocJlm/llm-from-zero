export function seriesFor(pair,layer){
  if(!['mel','encoder'].includes(layer))throw new RangeError('layer')
  if(!pair.mel.length||pair.mel.length!==2*pair.encoder.length)throw new Error('expected a 2:1 grid')
  const values=pair[layer]
  if(!values.every(x=>Number.isFinite(x)&&x>=0))throw new Error('invalid absolute difference')
  const peak=Math.max(...values),step=layer==='mel'?10:20
  return {values,step,peak,firstPeak:peak?values.indexOf(peak):null,
    middle:Math.floor(values.length/2),last:values.length-1}
}
export function indexAt(ms,series){
  if(!Number.isFinite(ms))throw new RangeError('time')
  return Math.max(0,Math.min(series.last,Math.floor(ms/series.step)))
}
