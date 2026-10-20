const need=(condition,message)=>{if(!condition)throw Error(message)}
export function factorialRecord(data,{weighting='question',factor='a'}={}){
  need(['question','parent'].includes(weighting),'unsupported_weighting')
  need(['a','b'].includes(factor),'unsupported_factor')
  const result=structuredClone(data[weighting]),other=factor==='a'?'b':'a'
  const cells=['00','10','01','11'].map(key=>({
    key,a:Number(key[0]),b:Number(key[1]),mean:result.means[key]
  }))
  const rows=data.fixture.questions.map(q=>({
    ...q,weight:result.weights[q.id],
    scores:cells.map(c=>data.fixture.cells.find(x=>x.a===c.a&&x.b===c.b).scores[q.id]),
    interaction:result.per_question_interaction[q.id]
  }))
  return {weighting,factor,other,cells,rows,result,
    conditional:[result.contrasts[`${factor}_at_${other}0`],result.contrasts[`${factor}_at_${other}1`]],
    average:result.contrasts[`${factor}_balanced_average`],
    interaction:result.contrasts.interaction_difference_of_differences,
    joint:result.contrasts.joint_vs_base,drops:result.contrasts.sum_of_full_model_drops,
    scope:'author-constructed scores; retained exact fractions, not model evaluation or inference'}
}
export function randomStateRecord(data,{organization='shared',draws=2}={}){
  need(['shared','separate'].includes(organization),'unsupported_state_organization')
  need([2,3].includes(draws),'unsupported_draw_count')
  const suffix=draws===2?'two':'three'
  const current=structuredClone(data.rng[`${organization}_${suffix}_draws`])
  const reference=structuredClone(data.rng[`${organization}_two_draws`])
  return {organization,draws,current,reference,
    same:current.augmentation_draws.every((v,i)=>v===reference.augmentation_draws[i]),
    scope:data.rng.scope,independence_claim:false}
}
