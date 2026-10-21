// Original teaching arithmetic. No inference, judge, or performance measurement.
export function parameterLedger(row, mode = 'published') {
  if (!['published', 'teaching'].includes(mode)) throw new RangeError('unknown construction mode')
  const d=row.hidden_size, n=row.layers, v=mode==='teaching'?10000:row.vocabulary, t=mode==='teaching'?512:row.position_slots
  if (![d,n,v,t,row.heads].every(x=>Number.isSafeInteger(x)&&x>0) || d%row.heads) throw new RangeError('invalid dimensions')
  const parts=[
    {id:'token',label:'词嵌入',count:v*d,formula:`${v} × ${d}`},
    {id:'position',label:'位置嵌入',count:t*d,formula:`${t} × ${d}`},
    {id:'blocks',label:'全部block',count:n*(12*d*d+10*d),formula:`${n} × (12 × ${d}² + 10 × ${d})`},
    {id:'norm',label:'最终归一化',count:2*d,formula:`2 × ${d}`}
  ]
  const total=parts.reduce((sum,p)=>sum+p.count,0)
  return {mode,vocabulary:v,positions:t,width:d,layers:n,heads:row.heads,headDim:d/row.heads,parts,total,fp32Bytes:4*total,maskBytes:n*t*t}
}

function number(value){
  if (typeof value==='boolean'||value===null||value===undefined||String(value).trim()==='') return null
  const result=Number(value)
  return Number.isFinite(result)?result:null
}
export function normalizedScore(score, low, high){
  const values=[score,low,high].map(number)
  if(values.some(v=>v===null))return {value:null,reason:'请完整填写三个有限数值。'}
  const [s,a,b]=values
  if(b<a)return {value:null,reason:'最大值小于最小值，不能作为这一列的端点。'}
  if(b===a)return {value:null,reason:'两个端点相同，分母为0，归一化未定义。'}
  const numerator=s-a,denominator=b-a,value=numerator/denominator
  if(![numerator,denominator,value].every(Number.isFinite))return {value:null,reason:'数值范围超出当前计算精度，请使用较小的教学数值。'}
  return {value,numerator,denominator,outside:s<a||s>b,reason:null}
}

// Python str.split whitespace set, including C0 separators and NEL, excluding BOM.
export function words(text){return String(text).split(/[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+/u).filter(Boolean)}
export function overlapCounts(candidate, reference, n=2){
  if(!Number.isSafeInteger(n)||n<1||n>4)throw new RangeError('n must be 1 to 4')
  const grams=text=>{const w=words(text);return Array.from({length:Math.max(0,w.length-n+1)},(_,i)=>w.slice(i,i+n))}
  const ref=grams(reference),refCount=new Map()
  for(const gram of ref){const key=JSON.stringify(gram);refCount.set(key,(refCount.get(key)||0)+1)}
  const remaining=new Map(refCount)
  const rows=grams(candidate).map((gram,i)=>{
    const key=JSON.stringify(gram),member=refCount.has(key),clipped=(remaining.get(key)||0)>0
    if(clipped)remaining.set(key,remaining.get(key)-1)
    return {position:i+1,words:gram,member,clipped}
  })
  const membership=rows.filter(r=>r.member).length,clipped=rows.filter(r=>r.clipped).length,denominator=rows.length
  return {rows,membership,clipped,denominator,referencePositions:ref.length,
    membershipValue:denominator?membership/denominator:null,clippedValue:denominator?clipped/denominator:null}
}
