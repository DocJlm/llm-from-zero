import data from '../data/stable-block-lab.json' with {type:'json'}
export function fractionValue(value){
  if(typeof value!=='string'||!/^\d+(?:\/[1-9]\d*)?$/.test(value))throw new TypeError('Invalid nonnegative fraction')
  const [n,d='1']=value.split('/').map(Number);return n/d
}
export function maskCase(block,probability,policy){
  const row=data.mask.find(x=>x.block===block&&x.probability===probability&&x.policy===policy)
  if(!row)throw new RangeError('Unsupported mask condition')
  return {...row,histogram:row.histogram.map((exact,count)=>({count,exact,value:fractionValue(exact)})),emptyValue:fractionValue(row.empty),expectedValue:fractionValue(row.expected)}
}
export function cacheCase(prompt,steps){
  const row=data.cache.find(x=>x.prompt_length===prompt&&x.steps===steps)
  if(!row)throw new RangeError('Unsupported cache condition')
  return row
}
export function percent(x){return (x*100).toFixed(2)+'%'}
