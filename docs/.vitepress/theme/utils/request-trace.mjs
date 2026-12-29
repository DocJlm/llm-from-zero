import { filterProbabilities, selectInterval } from './sampling.mjs'

// Lab23, validation/default/report.json. Only these four saved paths are supported.
// The same final symbol can follow different histories. Use the observed step's row.
const vocab = ['我','学','用','AI','。','你','<EOS>']
const ids = {
  greedy: [1,3,4,6],
  base: [1,3,4,5,1,3,1,3,0,1,2,3],
  filtered: [1,3,4,6],
  truncated: [1,3]
}
const draws = [
  0.32383276483316237,0.15084917392450192,0.6509344730398537,0.07243628666754276,
  0.5358820043066892,0.36568891691258554,0.057998924774706806,0.5074357331894203,
  0.03749565844198488,0.4336456836623859,0.06985542357461894,0.09071301334386506
]
const weights = [
  [1,60,25,5,1,1,7], [3,3,2,75,5,2,10], [1,2,1,5,126,1,4],
  [2,1,1,2,1,3,90], [3,6,3,15,28,3,12]
]
const rows = [0,1,2,3,0,1,4,1,4,0,1,1]
export const names = Object.freeze({
  greedy: '贪心', base: '原分布采样', filtered: '过滤后采样', truncated: '只选两枚'
})

export function traceStep(mode, step) {
  if (!Object.hasOwn(ids,mode) || !Number.isInteger(step) || step < 1 || step > ids[mode].length)
    throw new RangeError('记录中没有这一步')
  const path = ids[mode]
  const selected = path[step-1]
  const picked = path.slice(0,step)
  const sampled = mode === 'base' || mode === 'filtered'
  const draw = sampled ? draws[step-1] : null
  const params = mode === 'filtered' ? [0.8,3,0.9] : [1,0,1]
  const {raw,final} = filterProbabilities(weights[rows[step-1]],...params)
  const expected = sampled ? selectInterval(final,draw) : raw.indexOf(Math.max(...raw))
  if (expected !== selected) throw new Error('选择与保存的轨迹不符')
  const sum = n => final.slice(0,n).reduce((x,y)=>x+y,0)
  const visible = picked.filter(x=>x!==6).map(x=>vocab[x]).join('')
  return {
    count: path.length, step, prefix: ['<BOS>','我',...picked.slice(0,-1).map(x=>vocab[x])],
    picked, selected, token: vocab[selected], visible, raw: raw[selected], draw,
    distribution: raw, selection: sampled ? final : raw.map((_,i)=>Number(i===selected)),
    interval: sampled ? [sum(selected), Math.min(1,sum(selected+1))] : null,
    status: selected === 6 ? '遇到 EOS' : step === path.length ? '用完新增预算' : '继续'
  }
}
