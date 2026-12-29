export const profiles = {
  learner:'原设置', 'no-prefix':'不加前缀', lowercase:'转小写', mean:'平均池化', teacher:'教师范围'
}
export function compareRanks(question,key) {
  const row=question.choices[key]
  if(!Object.hasOwn(question.choices,key) || !Object.hasOwn(profiles,key))
    throw new RangeError('当前问题没有这个实验条件')
  const base=question.choices.learner.hits
  const hits=row.hits.map(([id,score,supports],i)=>{
    const old=base.findIndex(([doc])=>id===doc)
    const change=old<0?'新进前四':old===i?'名次不变':old>i?'上升 '+(old-i)+' 位':'下降 '+(i-old)+' 位'
    return {id,score,supports,change}
  })
  return {input:row.input,tokens:row.tokens,hits,support:hits.filter(d=>d.supports).map(d=>d.id)}
}
