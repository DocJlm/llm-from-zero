async page => {
 const reference=await page.evaluate(async()=>await(await fetch('/llm-from-zero/labs/146-mode-boundaries/interactive-reference.json')).json())
 const result=await page.evaluate(async ref=>{
  const shape=document.querySelector('[data-head-geometry]'),mode=document.querySelector('[data-mode-boundary]'),tick=()=>new Promise(r=>requestAnimationFrame(r))
  const set=(root,values)=>{for(const [key,value]of Object.entries(values)){const e=root.querySelector('[data-control="'+key+'"]');if(!e)throw Error('Missing '+key);e.value=String(value);e.dispatchEvent(new Event(e.type==='range'?'input':'change',{bubbles:true}))}}
  for(const row of ref.geometry){set(shape,row.input);await tick();for(const key of ['cacheBytes','naiveBytes'])if(shape.querySelector('[data-value="'+key+'"]').dataset.number!==String(row.expected[key]))throw Error('Geometry '+key);if(Number(shape.querySelector('[data-value="qWidth"]').textContent)!==row.expected.qWidth)throw Error('Projection')}
  for(const row of ref.protocol){set(mode,row.input);await tick();set(mode,{count:row.count});await tick();const reason=mode.querySelector('[data-value="reason"]').textContent;if(reason!==(row.expected.result.error||'parseable'))throw Error('Protocol '+JSON.stringify(row));const correct=Number(mode.querySelector('[data-value="correct"]').textContent);if(correct!==Number(row.expected.result.parseable&&row.expected.result.answer==='9'))throw Error('Answer');if(mode.querySelectorAll('.mode-tokens .fed').length!==row.count)throw Error('Token count')}
  const ids=[...document.querySelectorAll('[data-head-geometry] [id],[data-mode-boundary] [id]')].map(e=>e.id);if(new Set(ids).size!==ids.length)throw Error('Duplicate IDs');for(const label of document.querySelectorAll('.branch-controls label,.mode-scrubber'))if(!document.getElementById(label.htmlFor))throw Error('Label')
  return {geometry_states:ref.geometry.length,protocol_states:ref.protocol.length,unique_ids:ids.length,labels_valid:true}
 },reference)
 await page.reload();await page.locator('[data-mode-boundary]').waitFor();
 await page.getByRole('button',{name:'回到 0.5B 的 24GiB 算例',exact:true}).click();await page.getByRole('button',{name:'恢复完整正确的 fast 夹具',exact:true}).click()
 const slider=page.locator('[data-mode-boundary] input[type=range]');await slider.focus();await slider.press('Home');await page.waitForFunction(()=>document.querySelector('[data-mode-boundary] [data-value="reason"]').textContent==='incomplete_answer_open');await slider.press('End');await page.waitForFunction(()=>document.querySelector('[data-mode-boundary] [data-value="correct"]').textContent==='1')
 return {passed:true,...result,keyboard_range:true,reset_buttons:true,errors:page.__hunyuanAudit.errors}
}
