// Both columns count valid targets, not samples or milliseconds.
export function windowState(row) {
  const {local_counts:local,global_counts:global,skipped}=row
  if(local.length!==2||global.length!==2||local.some(v=>v.length!==2||v.some(n=>!Number.isInteger(n)||n<0)))
    throw new Error('invalid local counts')
  if(global.some((n,i)=>n!==local[0][i]+local[1][i]))throw new Error('wrong global counts')
  if(skipped!==global.every(n=>n===0))throw new Error('wrong update decision')
  const workers=local.map(v=>skipped?'一起跳过':v.every(n=>n===0)?'送出零梯度':'参与计算')
  return {workers,action:skipped?'跳过本窗':global[1]===0?'只计主损失，仍更新':'两项都计，更新一次'}
}
