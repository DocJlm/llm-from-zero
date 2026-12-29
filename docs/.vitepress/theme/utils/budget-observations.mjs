// Count completed generation records separately from prepared prompts.
export function coverage(rows,budget) {
  const seen=new Set()
  let observed=0,exact=0,truncated=0
  for(const row of rows){
    if(!row.id||seen.has(row.id))throw new Error('duplicate or missing query id')
    seen.add(row.id)
    const choices=row.outputs.filter(x=>x.budget===budget)
    if(choices.length!==1)throw new Error('expected one input per budget')
    const [item]=choices
    if(!Number.isInteger(item.input)||!Number.isInteger(item.visual)||item.input<item.visual||item.visual<0)
      throw new Error('invalid input length')
    if(!item.finish){
      if(item.answer!==undefined||item.score!==undefined)throw new Error('missing finish status')
      continue
    }
    if(!['eos','length'].includes(item.finish)||typeof item.answer!=='string'||typeof item.score?.strict!=='boolean')
      throw new Error('invalid generation record')
    observed++
    truncated+=Number(item.finish==='length')
    exact+=Number(item.score.strict)
  }
  return {planned:seen.size,observed,pending:seen.size-observed,truncated,exact}
}
