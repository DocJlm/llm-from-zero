// Original record-level and scalar illustrations, not model activations or benchmarks.
export const CARDS=['E02 · U.P1 → U.T3','E11 · U.T3 → U.C0','E19 · U.C0 → BLUE','E05 · V.P1 → V.T2','E13 · V.T2 → V.C1','E21 · V.C1 → RED']
export const PATTERNS={full:'FFFFFF',group:'FSSFSS',once:'FSSSSS'}
export const QUERIES={parcel:'U.P1的封条颜色',box:'U.T3的封条颜色'}
const scores={parcel:[[9,4,2,8,0,0],[2,9,8,3,1,1],[1,7,9,0,2,2],[1,9,8,2,4,4],[2,5,9,1,3,3],[1,3,9,2,8,8]],box:[[2,9,8,3,0,0],[1,8,9,2,3,3],[2,7,9,1,4,4],[1,9,8,2,3,3],[2,4,9,1,8,8],[1,2,9,3,7,7]]}
function own(o,k){return Object.hasOwn(o,k)}
export function indexPath({pattern='group',query='parcel',k=2,prefix=6,sink=0}={}){
 if(!own(PATTERNS,pattern)||!own(QUERIES,query)||![1,2,3,6].includes(k)||![3,6].includes(prefix)||![0,2].includes(sink))throw Error('不支持的选址设置')
 const needed=query==='parcel'?[0,1,2]:[1,2],rows=[];let anchor=0,selected=[]
 for(let layer=0;layer<6;layer++){
  const kind=PATTERNS[pattern][layer],local=Array.from({length:prefix},(_,j)=>j).sort((a,b)=>scores[query][layer][b]-scores[query][layer][a]||a-b).slice(0,k)
  if(kind==='F'){anchor=layer;selected=[...local]}
  const logits=selected.map(j=>.15*(layer+1)*(j+1)+(query==='box'?.2*(-1)**j:0)),values=selected.map(j=>(-1)**j*(j+1)+.1*layer),offset=Math.max(sink,...logits),den=Math.exp(sink-offset)+logits.reduce((s,x)=>s+Math.exp(x-offset),0),weights=logits.map(x=>Math.exp(x-offset)/den),sinkWeight=Math.exp(sink-offset)/den
  rows.push({layer,kind,anchor,selected:[...selected],local,logits,values,weights,sinkWeight,output:weights.reduce((s,w,i)=>s+w*values[i],0),evidenceHit:needed.filter(j=>selected.includes(j)).length})
 }
 return {rows,needed,full:rows.filter(r=>r.kind==='F').length,shared:rows.filter(r=>r.kind==='S').length,selectionWork:rows.filter(r=>r.kind==='F').length*prefix,mainKVLayers:6,mainReads:6*Math.min(k,prefix)}
}
export const STREAMS={same:[1,1,1,1],split:[1,-.5,2,.5],zero:[0,0,0,0]}
export const PRESETS={initial:-Math.log(3),zero:0,open:2}
const PRE=[[1,0,-1,0],[0,1,0,-1],[1,1,0,0],[0,0,1,1]],POST=[[0,1,-1,0],[1,0,0,-1],[-1,0,1,0],[0,-1,0,1]],HEAD=[[1,0,0,-1],[0,1,-1,0],[1,0,1,0],[0,1,0,1]]
const sigmoid=x=>1/(1+Math.exp(-x)),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),rms=x=>Math.sqrt(dot(x,x)/4+1e-6)
export function fourStreams({input='split',pre='initial',post=0,scale=.01}={}){
 if(!own(STREAMS,input)||!own(PRESETS,pre)||![-2,0,2].includes(post)||![.01,1].includes(scale))throw Error('不支持的四流设置')
 const x=[...STREAMS[input]],norm=rms(x),read=PRE.map(w=>sigmoid(scale*dot(w,x)/norm+PRESETS[pre])+1e-6),write=POST.map(w=>2*sigmoid(scale*dot(w,x)/norm+post)+1e-6),z=dot(read,x),normalized=z/Math.sqrt(z*z+1e-6),update=.5*normalized,after=x.map((v,i)=>v+write[i]*update),afterNorm=rms(after),head=HEAD.map(w=>sigmoid(scale*dot(w,after)/afterNorm-Math.log(3))+1e-6)
 return {x,norm,read,readSum:read.reduce((a,b)=>a+b,0),write,z,normalized,update,after,head,output:dot(head,after)}
}
