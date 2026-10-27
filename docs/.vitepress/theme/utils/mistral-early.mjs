// Original, deterministic teaching arithmetic; no model inference.
function integer(x,min,max,name){if(!Number.isInteger(x)||x<min||x>max)throw new RangeError(name)}
export function windowState(q=15,window=4,layers=2,evidence=9){
 integer(q,0,15,'query');integer(window,1,8,'window');integer(layers,1,4,'layers');integer(evidence,0,15,'evidence')
 const directStart=Math.max(0,q-window+1),reachStart=Math.max(0,q-layers*(window-1))
 const direct=Array.from({length:q-directStart+1},(_,i)=>directStart+i)
 const reachable=Array.from({length:q-reachStart+1},(_,i)=>reachStart+i)
 const slots=Array.from({length:window},(_,slot)=>({slot,position:null}))
 for(const p of direct)slots[p%window].position=p
 const classify=p=>p>q?'future':p>=directStart?'direct':p>=reachStart?'indirect':'outside'
 return {q,window,layers,evidence,direct,reachable,slots,evidenceState:classify(evidence),
  positions:Array.from({length:16},(_,position)=>({position,state:classify(position)})),
  historicalWrong:Array.from({length:q-Math.max(0,q-window)+1},(_,i)=>Math.max(0,q-window)+i),
  theoreticalSpan:1+layers*(window-1)}
}
export const expertOutputs=Object.freeze([[1,0],[0,1],[2,1],[-1,2],[1,-2],[3,1],[-2,-1],[0,3]].map(Object.freeze))
export const defaultLogits=Object.freeze([3,1,-1,0,-2,2,-3,-4])
function softmax(xs){const m=Math.max(...xs),es=xs.map(x=>Math.exp(x-m)),sum=es.reduce((a,b)=>a+b,0);return es.map(x=>x/sum)}
export function routeTop2(logits=defaultLogits){
 if(!Array.isArray(logits)||logits.length!==8||logits.some(x=>!Number.isFinite(x)||x< -4||x>4))throw new RangeError('eight finite logits in [-4,4] required')
 const selected=Array.from({length:8},(_,i)=>i).sort((a,b)=>logits[b]-logits[a]||a-b).slice(0,2)
 const selectedWeights=softmax(selected.map(i=>logits[i])),full=softmax(logits)
 const weights=logits.map((_,i)=>selected.includes(i)?selectedWeights[selected.indexOf(i)]:0)
 const output=[0,1].map(j=>weights.reduce((sum,w,i)=>sum+w*expertOutputs[i][j],0))
 const wrongOutput=[0,1].map(j=>selected.reduce((sum,i)=>sum+full[i]*expertOutputs[i][j],0))
 return {selected,weights,output,wrongOutput,wrongMass:selected.reduce((sum,i)=>sum+full[i],0),sum:weights.reduce((a,b)=>a+b,0)}
}
export function compareRoutes(selected,scenario){
 if(!Array.isArray(selected)||selected.length!==2||selected[0]===selected[1])throw new RangeError('two distinct experts required')
 selected.forEach(x=>integer(x,0,7,'expert'))
 const [a,b]=selected,others=Array.from({length:8},(_,i)=>i).filter(i=>!selected.includes(i))
 const options={sameFirst:[a,others[0]],sharedSecond:[others[0],a],reversed:[b,a],disjoint:others.slice(0,2)}
 if(!Object.hasOwn(options,scenario))throw new RangeError('scenario')
 const next=options[scenario],overlap=next.filter(i=>selected.includes(i)).length
 return {next,firstSame:a===next[0],overlap:overlap>0,sameSet:overlap===2}
}
