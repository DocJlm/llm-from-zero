async page => {
 const ref=await page.evaluate(async()=>await(await fetch('/llm-from-zero/labs/147-state-budget/interactive-reference.json')).json())
 const result=await page.evaluate(async ref=>{
  const root=document.querySelector('[data-state-carry]'),tick=()=>new Promise(r=>requestAnimationFrame(r));let hidden=0
  for(const row of ref.state){for(const [key,value]of Object.entries(row.input)){const e=root.querySelector('[data-control="'+key+'"]');e.value=String(value);e.dispatchEvent(new Event('change',{bubbles:true}))}await tick()
   const exp=row.expected;for(const [key,value]of Object.entries({referenceH:exp.reference.final.h,resumedH:exp.resumed.final.h,resumedQ:exp.resumed.final.q,match:Number(exp.sameState)}))if(root.querySelector('[data-value="'+key+'"]').dataset.number!==String(value))throw Error('state mismatch '+JSON.stringify(row))
   for(const key of ['snapshot','restored']){const text=root.querySelector('[data-value="'+key+'"]').textContent;if(text!==`h = ${exp[key].h}，q = ${exp[key].q}`)throw Error(key)}
   if(!root.querySelector('[data-value=resumedQ]').textContent.includes('再读入0，h变成 '+exp.resumed.nextH))throw Error('next input')
   if(exp.sameH&&!exp.sameQ){hidden++;if(!root.querySelector('[data-value=match]').textContent.includes('碰巧相同'))throw Error('hidden state warning')}
  }
  const ids=[...document.querySelectorAll('[data-state-carry] [id],[data-adaptive-budget] [id]')].map(e=>e.id);if(new Set(ids).size!==ids.length)throw Error('duplicate ID');for(const label of document.querySelectorAll('.branch-controls label,.budget-scrubber'))if(!document.getElementById(label.htmlFor))throw Error('unlabelled control')
  return {state_cases:ref.state.length,hidden_state_cases:hidden,unique_ids:ids.length,labels_valid:true}
 },ref)
 return {passed:true,...result,errors:page.__hunyuanAudit.errors}
}
