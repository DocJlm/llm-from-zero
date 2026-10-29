function integer(x, low, high) {
  if (!Number.isInteger(x) || x < low || x > high) throw new RangeError('integer_out_of_range')
}
// A three-revision teaching example; the downloadable corpus uses four per entity.
export function ledgerState(order = 'revision', cancelled = [5], count = null) {
  if (!['revision', 'late-low'].includes(order)) throw new RangeError('unknown_order')
  if (!Array.isArray(cancelled) || new Set(cancelled).size !== cancelled.length || cancelled.some(x => ![1, 3, 5].includes(x))) throw new RangeError('invalid_cancellations')
  const records = [{revision:1,value:6},{revision:3,value:6},{revision:5,value:2}]
  const ordered = order === 'revision' ? records : [records[2],records[1],records[0]]
  const events = [...ordered.map(x => ({type:'SET',...x})), ...[...cancelled].sort((a,b)=>a-b).map(revision => ({type:'CANCEL',revision}))]
  if (count === null) count = events.length
  integer(count,0,events.length)
  const visible = events.slice(0,count), sets = visible.filter(x => x.type === 'SET'), removed = new Set(visible.filter(x=>x.type === 'CANCEL').map(x=>x.revision))
  const surviving = sets.filter(x => !removed.has(x.revision)).sort((a,b)=>b.revision-a.revision)
  const answer = x => x ? {value:x.value,revision:x.revision} : {value:null,revision:null}
  const correct = answer(surviving[0]), last = answer(sets.at(-1)), ignoreCancel = answer([...sets].sort((a,b)=>b.revision-a.revision)[0])
  const wrongReference = {value:correct.value,revision:last.revision}
  const assess = prediction => ({...prediction,valid:(prediction.value===null)===(prediction.revision===null),valueCorrect:prediction.value===correct.value,referenceCorrect:prediction.revision===correct.revision,exact:prediction.value===correct.value&&prediction.revision===correct.revision})
  return {events,count,complete:count===events.length,correct,records:sets.map(x=>({...x,cancelled:removed.has(x.revision)})),rules:[
    {id:'last',name:'最后到达的 SET',...assess(last)},
    {id:'ignore',name:'最大修订，忽略撤销',...assess(ignoreCancel)},
    {id:'reference',name:'正确值，最后引用',...assess(wrongReference)},
  ]}
}

export const resourceModels = Object.freeze({
  small4: Object.freeze({name:'Small4',layers:36,kvPerLayer:320,draftParameters:391666176,draftKV:640,description:'36 × (256 低秩状态 + 64 旋转 key)'}),
  medium35: Object.freeze({name:'Medium3.5',layers:88,kvPerLayer:2048,draftParameters:3070291968,draftKV:4096,description:'88 × (2 × 8 KV头 × 128)'}),
  large3: Object.freeze({name:'Large3',layers:61,kvPerLayer:576,draftParameters:11653176320,draftKV:576,description:'61 × (512 低秩状态 + 64 旋转 key)'}),
})
export function resourceState(model='small4',tokens=262144,batch=1,bytes=2,draft=false) {
  if (!Object.hasOwn(resourceModels,model)) throw new RangeError('unknown_model')
  integer(tokens,1,262144);integer(batch,1,4)
  if (![2,4].includes(bytes) || typeof draft !== 'boolean') throw new RangeError('invalid_resource_setting')
  const m=resourceModels[model],multiplier=tokens*batch*bytes,mainBytes=m.layers*m.kvPerLayer*multiplier,draftBytes=draft?m.draftKV*multiplier:0
  return {model:m,mainBytes,draftBytes,totalBytes:mainBytes+draftBytes,mainGiB:mainBytes/2**30,draftGiB:draftBytes/2**30,totalGiB:(mainBytes+draftBytes)/2**30,draftParameters:draft?m.draftParameters:0}
}
