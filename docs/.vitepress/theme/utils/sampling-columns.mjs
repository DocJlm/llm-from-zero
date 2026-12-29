// Three frozen nearest-neighbour routes, all starting with the same four columns.
// The accumulator describes this Pillow code path, not every nearest-neighbour implementation.
export const widths = {G08:8,G09:7,G12:2}

export function columns(id){
  if(!Object.hasOwn(widths,id)) throw new RangeError('未记录的缩放方式')
  const w=widths[id],step=4/w
  const reverse=id==='G12'
  const original=col=>reverse?3-col:col
  let here=step/2
  return Array.from({length:w},(_,x)=>{
    const numerator=2*(2*x+1)
    const ideal=Math.floor(numerator/w)
    const chosen=Math.floor(here)
    const point=here
    here+=step
    return {x,ratio:numerator+'/'+w,ideal,point,chosen,original:original(chosen),
      expected:original(ideal),different:chosen!==ideal}
  })
}
