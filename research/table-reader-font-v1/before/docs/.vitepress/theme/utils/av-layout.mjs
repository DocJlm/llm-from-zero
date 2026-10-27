// Original teaching arithmetic; no model, tokenizer or media inference.
const integer=(v,a,b)=>Number.isInteger(v)&&v>=a&&v<=b
export const AV_ORDERS=Object.freeze(['image,video,audio','image,audio,video','video,image,audio','video,audio,image','audio,image,video','audio,video,image'])
export const AV_CANVASES=Object.freeze([[512,896],[768,1344],[1024,1792]].map(Object.freeze))
export function referenceSequence({order=AV_ORDERS[0],soundtrack=true,large=false,audio=5}={}){
  if(!AV_ORDERS.includes(order)||typeof soundtrack!=='boolean'||typeof large!=='boolean'||![3,5].includes(audio))throw new RangeError('Invalid reference layout')
  const blocks=[],labels=[],counts={image:0,video:0,audio:0};let row=0,clock=4
  const add=(name,source,modality,n,start,condition)=>{blocks.push({name,source,modality,rows:n,first:row,last:row+n-1,time:start,condition});row+=n}
  const stereo=(name,source,n,t,condition)=>{add(name+' 左',source,'audio',n,t,condition);add(name+' 右',source,'audio',n,t,condition)}
  add('条件编码','prompt','text',4,0,true)
  for(const kind of order.split(',')){
    if(kind==='image'){
      const label=`<Picture ${++counts.image}>`;labels.push({asset_id:'appearance',label,kind:'image'})
      add(label,'appearance','video',6,clock,true);clock+=1
    }else if(kind==='video'){
      if(soundtrack){const label=`<Audio ${++counts.audio}>`;labels.push({asset_id:'motion-with-sound',label,kind:'soundtrack'});stereo(label+' 声轨','motion-with-sound',4,clock,true)}
      const label=`<Video ${++counts.video}>`;labels.push({asset_id:'motion-with-sound',label,kind:'video'})
      add(label,'motion-with-sound','video',6,clock,true);clock+=15 // 5/3 × (1+4+4)
    }else{
      const label=`<Audio ${++counts.audio}>`;labels.push({asset_id:'sound',label,kind:'audio'});stereo(label+' 独立','sound',3,clock,true);clock+=3
    }
  }
  stereo('目标','target',audio,clock,false);add('目标画面','target','video',large?42:8,clock,false)
  return {blocks,labels,rows:row,targetOrigin:clock,videoReferenceRows:12,audioReferenceRows:soundtrack?14:6,targetVideoRows:large?42:8,targetAudioRows:2*audio}
}
export function videoBudget({frames=240,canvas=1}={}){
  if(!integer(frames,1,400)||!integer(canvas,0,2))throw new RangeError('Invalid frame/canvas choice')
  const aligned=5+17*Math.max(0,Math.ceil((frames-5)/17)),latent=5*((aligned-5)/17)+2
  const [height,width]=AV_CANVASES[canvas],audioEach=Math.round(aligned*5/3)
  const videoRows=latent*(height/32)*(width/32),audioRows=2*audioEach,rows=100+videoRows+audioRows
  return {requested:frames,aligned,latent,seconds:aligned/24,valid:aligned>=120&&aligned<=360,height,width,audioEach,videoRows,audioRows,rows,stateBytes:rows*5376*2,oneHeadScoreBytes:rows*rows*2}
}
export function dualSchedule(points=20,step=9){
  if(!integer(points,2,50)||!integer(step,0,points-1))throw new RangeError('Invalid sigma grid')
  const base=1-step/(points-1),shift=s=>s*base/(1+(s-1)*base)
  const videoSigma=shift(12),audioSigma=shift(3),videoT=1-videoSigma,audioT=1-audioSigma
  return {points,step,calls:points-1,terminal:step===points-1,videoSigma,audioSigma,videoT,audioT,visualConditionT:Math.max(videoT,.999),audioConditionT:1}
}
