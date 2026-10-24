// Original arithmetic and visibility demonstrations. No model is executed here.
export const LATENT_PATHS = Object.freeze({
  dit: { label: 'HunyuanDiT', down: 8, native: 4, input: 4, patch: 2 },
  base21: { label: 'Image 2.1 基础模型', down: 32, native: 64, input: 64, patch: 1 },
  refiner21: { label: 'Image 2.1 细化器', down: 16, native: 32, input: 128, patch: 1 },
  image30: { label: 'Image 3.0 当前生成图', down: 16, native: 32, input: 32, patch: 1 }
})
export const IMAGE_SIDES = Object.freeze([512, 768, 1024, 2048])
export function latentGeometry({ route = 'refiner21', height = 2048, width = 2048, bytes = 2 } = {}) {
  const p = LATENT_PATHS[route]
  if (!p || ![1, 2, 4].includes(bytes) || ![height, width].every(n => Number.isSafeInteger(n) && n >= 32 && n <= 4096 && n % (p.down * p.patch) === 0)) throw new RangeError('可整除的图像尺寸和1/2/4字节格式')
  const h = height / p.down, w = width / p.down, positions = h * w
  const nativeScalars = positions * p.native, modelScalars = positions * p.input
  return { route, height, width, bytes, latentH: h, latentW: w, nativeChannels: p.native,
    modelChannels: p.input, patch: p.patch, tokenH: h / p.patch, tokenW: w / p.patch,
    tokens: positions / (p.patch ** 2), patchScalars: p.input * p.patch ** 2,
    nativePositions: positions, nativeScalars, modelScalars,
    nativeBytes: nativeScalars * bytes, modelBytes: modelScalars * bytes, rgb8Bytes: height * width * 3,
    nativeMiB: nativeScalars * bytes / 1048576, modelMiB: modelScalars * bytes / 1048576,
    conditionChannels: route === 'refiner21' ? 64 : 0,
    conditionScalars: route === 'refiner21' ? positions * 64 : 0,
    duplicateFrames: route === 'refiner21' ? 2 : 1 }
}
export const PAPER_GROUPS = Object.freeze(['T0 文字', 'G1 加噪生成', 'C1 干净条件', 'T1 文字', 'G2 加噪生成'])
export const PAPER_MASK = Object.freeze([[1,0,0,0,0],[1,1,0,0,0],[1,0,1,0,0],[1,0,1,1,0],[1,0,1,1,1]])
export function paperVisibility(query = 4) {
  if (!Number.isInteger(query) || query < 0 || query > 4) throw new RangeError('论文示意查询组')
  return { query, visible: [...PAPER_MASK[query]], allowed: PAPER_MASK[query].flatMap((v,i) => v ? [i] : []) }
}
export const PUBLISHED_TOKENS = Object.freeze(Array.from({length:27},(_,i) => {
  if(i<3)return `${i} · 起始/文字`
  if(i<6)return `${i} · 条件图边界/尺寸`
  if(i===6)return '6 · 干净条件时间'
  if(i<11)return `${i} · 条件VAE`
  if(i===11)return '11 · 条件分隔'
  if(i<14)return `${i} · 条件ViT`
  if(i<19)return `${i} · 过渡文字/边界`
  if(i===19)return '19 · 当前时间'
  if(i===20)return '20 · 引导强度'
  if(i===21)return '21 · 下一时间'
  if(i<26)return `${i} · 当前生成图`
  return '26 · 结束标记'
}))
export function publishedMask() {
  return Array.from({length:27},(_,q)=>Array.from({length:27},(_,k)=>Number(k<=q || (q>=7&&q<14&&k>=7&&k<14) || (q>=22&&q<26&&k>=22&&k<26))))
}
export function publishedVisibility({query=22,phase='later'}={}) {
  if (!Number.isInteger(query)||query<0||query>26||!['first','later'].includes(phase)) throw new RangeError('公开夹具查询/阶段')
  const row=publishedMask()[query],updatedQueries=phase==='first'?Array.from({length:27},(_,i)=>i):[19,20,21,22,23,24,25]
  return {query,phase,visible:row,allowed:row.flatMap((v,i)=>v?[i]:[]),updatedQueries,selectedUpdated:updatedQueries.includes(query),stablePrefix:19,unusedEnd:1}
}
export const LAB_GROUPS=Object.freeze(['指令槽 T','条件图 C','时间 t','生成图 G'])
export const LAB_GROUP_MASK=Object.freeze([[1,1,0,0],[1,1,0,0],[1,1,1,1],[1,1,1,1]])
export const DEMO_TIMES=Object.freeze([1,0.5,0.25])
export function labVisibility({condition='clean',moment=1,policy='auto',query=3,textValid=5}={}) {
  if(!['clean','noisy','text'].includes(condition)||![0,1,2].includes(moment)||!['auto','keep'].includes(policy)||!Number.isInteger(query)||query<0||query>3||![5,6].includes(textValid))throw new RangeError('Lab151示意选项')
  const time=DEMO_TIMES[moment],source=[0.25,-0.5],noise=[1,-1]
  const current=condition==='text'?null:condition==='clean'?source:source.map((x,i)=>(1-time)*x+time*noise[i])
  const cacheUsed=moment>0&&(condition!=='noisy'||policy==='keep'),invalidReuse=cacheUsed&&condition==='noisy'
  const used=invalidReuse?noise:current,visible=[...LAB_GROUP_MASK[query]]
  return {condition,moment,policy,query,textValid,time,current,used,visible,
    allowedGroups:visible.flatMap((v,i)=>v?[i]:[]),prefixSlots:72,dynamicSlots:65,totalSlots:137,
    validPrefixKeys:textValid+64,visibleKeys:query<2?textValid+64:textValid+64+65,
    cacheUsed,invalidReuse,updatedQueries:cacheUsed?65:137,stablePrefix:condition!=='noisy'}
}
