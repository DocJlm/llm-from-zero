// Original deterministic teaching arithmetic, not model execution or training traces.
const assert=(ok,message)=>{if(!ok)throw new RangeError(message)}
export const KV_PRESETS=Object.freeze({small:{name:'四层教学模型',layers:4,q:4,kv:2,d:16},odd:{name:'三层：检查向上取整',layers:3,q:4,kv:2,d:16},large:{name:'Large 2024报告形状',layers:64,q:80,kv:8,d:80}})
export const TOKEN_COUNTS=Object.freeze([9,256,262144])
const preferences=suffix=>[0,0,0,0,...(suffix==='one'?[3,3,3,3]:[1,2,1,2])]
function assign(preferred,{policy,mode,capacity,seed}){
 const loads=[0,0,0,0],chosen=Array(8).fill(-1)
 const accept=(i,e)=>{chosen[i]=e;loads[e]++}
 const reclaim=i=>{const slots=loads.flatMap((load,e)=>Array(Math.max(0,capacity-load)).fill(e));if(slots.length)accept(i,slots[(seed+i)%slots.length])}
 if(mode==='dropless'){preferred.forEach((e,i)=>accept(i,e))}
 else if(policy==='batch'){
  preferred.forEach((e,i)=>{if(loads[e]<capacity)accept(i,e)})
  if(mode==='recycle')preferred.forEach((e,i)=>{if(chosen[i]<0)reclaim(i)})
 }else preferred.forEach((e,i)=>{if(loads[e]<capacity)accept(i,e);else if(mode==='recycle')reclaim(i)})
 return {chosen,loads}
}
export function expertCapacity(input={}){
 const c={policy:'causal',mode:'recycle',capacity:2,seed:0,suffix:'one',...input}
 assert(['causal','batch'].includes(c.policy)&&['dropless','drop','recycle'].includes(c.mode)&&['one','mixed'].includes(c.suffix),'Unknown route protocol')
 assert(Number.isInteger(c.capacity)&&c.capacity>=0&&c.capacity<=3&&Number.isInteger(c.seed)&&c.seed>=0&&c.seed<=3,'Capacity/order bounds')
 const preferred=preferences(c.suffix),result=assign(preferred,c),other=assign(preferences(c.suffix==='one'?'mixed':'one'),c)
 return {...result,preferred,otherPrefix:other.chosen.slice(0,4),prefixChanges:result.chosen.slice(0,4).filter((e,i)=>e!==other.chosen[i]).length,accepted:result.chosen.filter(e=>e>=0).length,dropped:result.chosen.filter(e=>e<0).length,reassigned:result.chosen.filter((e,i)=>e>=0&&e!==preferred[i]).length,sharedRows:8,totalSlots:c.mode==='dropless'?null:4*c.capacity,minimumDrops:c.mode==='dropless'?0:Math.max(0,8-4*c.capacity)}
}
export function kvStorage(input={}){
 const c={preset:'small',share:2,tokens:256,batch:1,bytes:4,storage:'shared',norm:'shared',...input},p=KV_PRESETS[c.preset]
 assert(p&&[1,2,4].includes(c.share)&&c.share<=p.layers&&TOKEN_COUNTS.includes(c.tokens)&&[1,2].includes(c.batch)&&[2,4].includes(c.bytes),'Invalid KV geometry')
 assert(['shared','duplicate'].includes(c.storage)&&['shared','layer'].includes(c.norm),'Unknown KV policy')
 const groups=Math.ceil(p.layers/c.share),unit=2*c.batch*c.tokens*p.kv*p.d*c.bytes,groupBytes=unit*groups,layerBytes=unit*p.layers,mhaBytes=2*c.batch*c.tokens*p.layers*p.q*p.d*c.bytes,aliasSafe=c.norm==='shared'||c.share===1
 return {...p,groups,groupBytes,layerBytes,mhaBytes,aliasSafe,selectedBytes:c.storage==='duplicate'?layerBytes:(aliasSafe?groupBytes:null),savedVsGQA:1-groupBytes/layerBytes,savedVsMHA:1-groupBytes/mhaBytes,owners:Array.from({length:p.layers},(_,i)=>Math.floor(i/c.share))}
}
export function bytesLabel(n){assert(Number.isFinite(n)&&n>=0,'Bytes must be finite');for(const [unit,divisor]of [['GiB',2**30],['MiB',2**20],['KiB',2**10]])if(n>=divisor)return Number((n/divisor).toFixed(3))+' '+unit;return n+' B'}
