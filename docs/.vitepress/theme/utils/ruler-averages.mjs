// Hunyuan-A13B report v1, Table 6. Store the published numbers in tenths.
export const bands = ['0–8K', '8K–32K', '32K–64K', '64K–128K']
export const rows = [
  { name:'Gemini 2.5 Pro', printed:817, values:[832, 800, 833, 802] },
  { name:'DeepSeek R1', printed:720, values:[754, 721, 721, 656] },
  { name:'Qwen3-A22B', printed:730, values:[766, 728, 729, 666] },
  { name:'Hunyuan-A13B', printed:767, values:[787, 753, 780, 739] }
]
// These are counterexamples to uniqueness, not the authors' aggregation rule.
export const presets = [
  { label:'四档等权', weights:[10,10,10,10] },
  { label:'试法甲', weights:[13,12,8,7] },
  { label:'试法乙', weights:[17,10,4,9] }
]

export function aggregate(weights) {
  if (!Array.isArray(weights) || weights.length !== 4 ||
      !Array.from(weights).every(x=>Number.isInteger(x)&&x>=0&&x<=24)) {
    throw new RangeError('Four integer weights from 0 to 24 are required')
  }
  const total = weights.reduce((a,b)=>a+b,0)
  if (!total) return { total, results:[], matches:null }
  const results = rows.map(({ name, printed, values })=>{
    const sum = values.reduce((acc, value, i)=>acc+weights[i]*value,0)
    // Round the original rational value once. Do not reuse the displayed approximation.
    const tenth = Math.floor((2*sum+total)/(2*total))
    return { name, printed, sum, tenth, match:tenth===printed }
  })
  return { total, results, matches:results.filter(row=>row.match).length }
}
