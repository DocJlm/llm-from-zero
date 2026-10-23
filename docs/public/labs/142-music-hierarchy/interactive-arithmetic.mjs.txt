// Original teaching examples. The grid is not a model prediction.
const integer=(x,a,b)=>Number.isInteger(x)&&x>=a&&x<=b
export const MUSIC_CODES=Object.freeze([[3,2,4,6,0,2,4,6],[8,5,7,1,3,5,7,1],[13,0,2,4,6,0,2,4],[2,3,5,7,1,3,5,7]].map(Object.freeze))
export function causalVisibility({frame=1,depth=3,leak=false}={}){
 if(!integer(frame,0,3)||!integer(depth,0,7)||typeof leak!=='boolean')throw new RangeError('Invalid frame/depth choice')
 const rows=MUSIC_CODES.map((codes,t)=>({frame:t,cells:codes.map((code,d)=>{
  const target=t===frame&&d===depth,history=t<frame,local=t===frame&&d<depth,visible=history||local||(leak&&target)
  return {frame:t,depth:d,code,visible,target,role:history?'history':local?'local':target?(leak?'leaked':'target'):'future'}
 })}))
 return {rows,historyCodes:8*frame,localCodes:depth+(leak?1:0),leaked:leak,targetCode:MUSIC_CODES[frame][depth],target:`帧${frame} · c${depth}`,predictor:depth===0?'全局模型':'局部模型'}
}
export function musicWindows({frames=300,steps=30,cfg=true,crop=true}={}){
 if(!integer(frames,1,9000)||![10,20,30].includes(steps)||typeof cfg!=='boolean'||typeof crop!=='boolean')throw new RangeError('Invalid music window inputs')
 const starts=frames<=200?[0]:Array.from({length:Math.ceil((frames-100)/100)},(_,i)=>100*i)
 let cursor=0,uncropped=0
 const chunks=starts.map((start,i)=>{
  const count=Math.min(200,frames-start),latent=Math.max(1,Math.floor(count*441/128)),left=crop&&i>0?86:0,right=crop&&i<starts.length-1?258:0,kept=latent-left-right,carryStart=Math.max(0,latent-344),carryEnd=Math.max(carryStart,latent-172)
  const row={index:i,start,end:start+count,count,latent,left,right,kept,keepRange:[left,latent-right],carryRange:[carryStart,carryEnd],carryUsed:i<starts.length-1,outputRange:[cursor,cursor+kept]};cursor+=kept;uncropped+=latent;return row
 })
 return {chunks,keptLatents:cursor,uncroppedLatents:uncropped,droppedLatents:uncropped-cursor,samples:cursor*512,seconds:cursor*512/44100,nominalSeconds:frames/25,calls:chunks.length*steps*(cfg?2:1)}
}
