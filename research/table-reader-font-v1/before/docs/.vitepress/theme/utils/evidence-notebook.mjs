// Exact, authored teaching calculations. No model calls, persistence or permission service.
const need=(ok,code)=>{if(!ok)throw new Error(code)}
const gcd=(a,b)=>{a=a<0n?-a:a;b=b<0n?-b:b;while(b){[a,b]=[b,a%b]}return a||1n}
const rat=(n,d=1n)=>{need(d!==0n,'zero_denominator');if(d<0n){n=-n;d=-d}const g=gcd(n,d);return [n/g,d/g]}
const add=(a,b)=>rat(a[0]*b[1]+b[0]*a[1],a[1]*b[1])
const sub=(a,b)=>add(a,[-b[0],b[1]])
const mul=(a,b)=>rat(a[0]*b[0],a[1]*b[1])
const cmp=(a,b)=>a[0]*b[1]<b[0]*a[1]?-1:a[0]*b[1]>b[0]*a[1]?1:0
const ceil=a=>a[0]>=0n?(a[0]+a[1]-1n)/a[1]:a[0]/a[1]
const floor=a=>-ceil([-a[0],a[1]])
const fraction=a=>a[1]===1n?String(a[0]):a[0]+'/'+a[1]
const number=a=>Number(a[0])/Number(a[1])
function decimal(value){
  const text=String(value);need(text.length<=24&&/^-?\d{1,9}(?:\.\d{1,9})?$/.test(text),'invalid_decimal')
  const negative=text.startsWith('-'),[whole,tail='']=text.replace(/^-/,'').split('.')
  return rat((negative?-1n:1n)*BigInt(whole+tail),10n**BigInt(tail.length))
}
const safe=fn=>{try{return {ok:true,...fn()}}catch(error){return {ok:false,error:error.message}}}
const integer=(value,max=100)=>{need(/^\d{1,6}$/.test(String(value)),'invalid_count');const n=Number(value);need(Number.isInteger(n)&&n<=max,'invalid_count');return n}

export const geometrySpec=Object.freeze({source:[600,900],crop:[100,200,500,800],resize:[200,300],pad:[10,20,30,40],view:[240,360]})
export function geometryExample({left='251',top='251',right='751',bottom='751',units='per1000'}={}){
  return safe(()=>{
    need(['pixel','per1000'].includes(units),'invalid_units')
    need([left,top,right,bottom].every(x=>/^\d{1,4}$/.test(String(x))),'integer_box_required')
    let box=[left,top,right,bottom].map(decimal)
    if(units==='per1000')box=box.map((p,i)=>mul(p,rat(BigInt(i%2?360:240),1000n)))
    need(cmp(box[0],box[2])<0&&cmp(box[1],box[3])<0,'empty_box')
    need(box.every((p,i)=>cmp(p,rat(0n))>=0&&cmp(p,rat(BigInt(i%2?360:240)))<=0),'outside_view')
    need(cmp(box[0],rat(10n))>=0&&cmp(box[1],rat(20n))>=0&&cmp(box[2],rat(210n))<=0&&cmp(box[3],rat(320n))<=0,'padding_selected')
    const source=box.map((p,i)=>add(rat(BigInt(i%2?200:100)),mul(sub(p,rat(BigInt(i%2?20:10))),rat(2n))))
    return {view_box:box.map(number),view_fractions:box.map(fraction),source_box:source.map(number),source_fractions:source.map(fraction),pixel_cover:source.map((p,i)=>Number(i<2?floor(p):ceil(p))),semantic_support:'unreviewed'}
  })
}

export function sampleExample({start='0.10001',end='0.10007'}={}){
  return safe(()=>{
    const a=decimal(start),b=decimal(end)
    need(cmp(a,b)<0,'empty_interval');need(cmp(a,rat(0n))>=0&&cmp(b,rat(1n))<=0,'outside_clip')
    const products=[a,b].map(x=>mul(x,rat(16000n))),local=products.map(ceil)
    need(local[1]>local[0],'empty_sample_selection')
    const original=local.map(n=>n+8000n)
    return {rate_hz:16000,clip_start:8000,clip_frames:16000,products:products.map(fraction),view_frames:local.map(Number),source_frames:original.map(Number),samples:Number(local[1]-local[0]),source_seconds:original.map(n=>fraction(rat(n,16000n))),semantic_support:'unreviewed'}
  })
}

export const citationCases=Object.freeze({
  correct:{label:'字段和引用相符',question:'A1行的VALUE是多少？',claim:'VALUE是18。',slots:['S1'],sources:['page-v1'],target:'VALUE / 18',mechanical:'passed',semantic:'supported',explanation:'作者逐字对照：18在A1的VALUE列，回答的字段、行和数字相符。'},
  wrong_column:{label:'数字真实，列却错了',question:'A1行的VALUE是多少？',claim:'VALUE是81。',slots:['S1'],sources:['page-v1'],target:'DETAIL / 81',mechanical:'passed',semantic:'unsupported',explanation:'框内确实有81；但它属于DETAIL列。坐标检查不知道问题要的是VALUE。'},
  duplicate:{label:'同一原件出现两次',question:'有两份独立资料支持18吗？',claim:'两份独立资料都支持18。',slots:['S1','S2'],sources:['page-v1','page-v1'],target:'两次都指向VALUE / 18',mechanical:'passed',semantic:'unsupported',explanation:'两个slot保留两个出现位置，却只有一个父原件。重复输入不能变成独立佐证。'},
  missing_slot:{label:'引用没有发送的槽位',question:'A1行的VALUE是多少？',claim:'VALUE是18，依据是S3。',slots:['S1'],sources:['page-v1'],target:'S3（本次未发送）',mechanical:'unknown_or_dropped_slot',semantic:'not_evaluated',explanation:'即使其他地方真的有18，也不能把没有纳入本次包的S3当成本轮依据。先修输入和引用对应。'},
  no_context:{label:'只有数字，没有表头',question:'这个6代表什么？',claim:'这6题都有充分依据。',slots:['S1'],sources:['number-crop'],target:'只有数字6的裁剪',mechanical:'passed',semantic:'unknown',explanation:'数字能定位，但裁剪没有说明它数的是哪一类题。作者参考判断为材料不足，需要表头或原页上下文。'}
})
export function citationExample(key='wrong_column'){
  const value=citationCases[key];need(value,'unknown_case')
  return {...value,slots:[...value.slots],sources:[...value.sources],independent_sources:new Set(value.sources).size,checker_semantic_status:value.mechanical==='passed'?'unreviewed':null,reference_kind:'authored semantic comparison, revealed separately'}
}

export function initialNoteState(){return {head:'v1',allowed:true,candidate:'v1',review:'unreviewed',notes:[],event:'先保存未审核笔记，再补审核，观察旧修订。'}}
export function noteAction(previous,action){
  const s=JSON.parse(JSON.stringify(previous)),current=s.allowed&&s.candidate===s.head
  if(action==='hide'){s.allowed=false;s.event='资料已隐藏；内容按当前可见范围投影。'}
  else if(action==='restore'){s.allowed=true;s.event='恢复可见性，不改变原件版本或保存时审核。'}
  else if(action==='replace'){s.head='v2';s.event='同一资产采用v2；旧候选与笔记仍绑定v1。'}
  else if(action==='prepare'){
    if(!s.allowed)s.event='source_forbidden：隐藏资料不能准备新的当前材料。'
    else{s.candidate=s.head;s.review='unreviewed';s.event='用当前原件准备了新的作者候选，审核重新待做。'}
  }else if(action==='review'||action==='save'){
    if(!current)s.event=s.allowed?'source_stale：历史候选不能直接保存为当前新修订。':'source_forbidden：资料已隐藏，不能审核或保存。'
    else if(action==='review'){s.review='supported';s.event='作者对当前候选明确审核为支持；旧笔记不回写。'}
    else{s.notes.push({revision:s.notes.length+1,source:s.candidate,review:s.review});s.event='已保存修订'+s.notes.length+'，带入当时的审核快照。'}
  }else throw new Error('unknown_action')
  return s
}
export function noteProjection(state){
  return {head:state.head,allowed:state.allowed,candidate:state.allowed?{source:state.candidate,visibility:state.candidate===state.head?'current':'historical',review:state.review}:null,notes:state.notes.map(n=>state.allowed?{...n,visibility:n.source===state.head?'current':'historical'}:{revision:n.revision,visibility:'redacted'}),event:state.event}
}

export function receiptExample({phase='after_commit',retry='same'}={}){
  need(['before_commit','after_commit','confirmed'].includes(phase),'invalid_phase');need(['same','changed','new_operation','new_note'].includes(retry),'invalid_retry')
  const original={operation_id:'Save01',note_id:'Note01',expected_revision:0,annotation:'原注释'},notes={},receipts={}
  const key=r=>JSON.stringify({note_id:r.note_id,expected_revision:r.expected_revision,annotation:r.annotation})
  function submit(r){
    const prior=receipts[r.operation_id]
    if(prior)return prior.request===key(r)?{outcome:'original_receipt',revision:prior.revision}:{outcome:'operation_conflict'}
    const rev=notes[r.note_id]?.revision||0
    if(rev!==r.expected_revision)return {outcome:'note_revision_conflict'}
    notes[r.note_id]={revision:rev+1,annotation:r.annotation};receipts[r.operation_id]={request:key(r),revision:rev+1}
    return {outcome:'committed',revision:rev+1}
  }
  if(phase!=='before_commit')submit(original)
  const before=Object.keys(notes).length,request={...original}
  if(retry==='changed')request.annotation='改过的注释'
  if(retry==='new_operation')request.operation_id='Save02'
  if(retry==='new_note'){request.operation_id='Save02';request.note_id='Note02'}
  const response=submit(request)
  return {visible_before:phase==='confirmed'?'已确认':'未确认',database_notes_before:before,retry_request:request,response,database_notes_after:Object.keys(notes).length,notes,scope:'authored transaction outcomes; current permission and candidate already assumed valid'}
}

export function denominatorExample({total=12,answered=9,located=8,supported=6}={}){
  return safe(()=>{
    const [N,A,L,S]=[total,answered,located,supported].map(v=>integer(v))
    need(S<=L&&L<=A&&A<=N,'inconsistent_counts')
    const ratio=(n,d)=>({numerator:n,denominator:d,value:d?n/d:null})
    return {total:N,answered:A,located:L,supported:S,missing:N-A,location_failed:A-L,support_unconfirmed:L-S,answer_coverage:ratio(A,N),location_given_answer:ratio(L,A),support_given_answer:ratio(S,A),support_all:ratio(S,N),kind:'author-defined counts; not measured model scores'}
  })
}
