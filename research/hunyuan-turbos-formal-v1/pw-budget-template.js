async page => {
 const reference=await page.evaluate(async()=>await(await fetch('/llm-from-zero/labs/147-state-budget/interactive-reference.json')).json())
 const result=await page.evaluate(async rows=>{
  const root=document.querySelector('[data-adaptive-budget]'),tick=()=>new Promise(r=>requestAnimationFrame(r)),phases={choice:'等待模式选择',think_open:'等待演算起始',think:'读取演算',answer_open:'等待答案起始',answer:'读取答案',eos:'等待 EOS',done:'结构已闭合'};let prefixes=0
  const set=(values)=>{for(const [key,value]of Object.entries(values)){const e=root.querySelector('[data-control="'+key+'"]');e.value=String(value);e.dispatchEvent(new Event(e.type==='range'?'input':'change',{bubbles:true}))}}
  const value=k=>root.querySelector('[data-value="'+k+'"]').textContent
  for(const row of rows){set(row.input);await tick();if(value('cap')!==String(row.cap))throw Error('cap');if(root.querySelector('[data-control=choice]').disabled!==(row.input.mode!=='auto'))throw Error('disabled choice')
   for(const exp of row.expected){set({count:exp.count});await tick();prefixes++
    const expected={reason:exp.result.error||'parseable',correct:String(Number(exp.correct)),selected:exp.state.mode||'尚未识别',phase:phases[exp.state.phase],certificate:exp.certificateValid===null?'不适用':exp.certificateValid?'正确':'未通过',consumed:exp.count+' / '+row.visible.length}
    for(const [key,v] of Object.entries(expected))if(value(key)!==v)throw Error(JSON.stringify({input:row.input,count:exp.count,key,want:v,actual:value(key)}))
    if(root.querySelectorAll('.budget-tokens .fed').length!==exp.count)throw Error('fed tokens')
   }
  }
  return {configurations:rows.length,prefix_states:prefixes}
 },reference.budget.slice(BATCH_START,BATCH_END))
 return {passed:true,...result,errors:page.__hunyuanAudit.errors}
}
