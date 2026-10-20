async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)}, checks=[],shots=[]
 const capture=async(w,name)=>{const viewport=page.viewportSize(),box=await w.boundingBox();await page.setViewportSize({width:viewport.width,height:Math.ceil(box.height)+180});await w.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-130,behavior:'instant'}));const path='output/playwright/capability1708-formal/final-clean-'+name+'.png';await w.screenshot({path,animations:'disabled'});shots.push(path);await page.setViewportSize(viewport)}
 try{

 const w=page.locator('[data-capability-mode="outcomes"]')
 const states=[{"model": "base", "split": "validation", "newNll": "2.460621", "oldNll": "0.935623", "counts": [11, 0, 29, 0, 0, 0, 0]}, {"model": "base", "split": "confirmation", "newNll": "2.494345", "oldNll": "0.903770", "counts": [9, 0, 31, 0, 0, 0, 0]}, {"model": "full-17081", "split": "validation", "newNll": "1.962958", "oldNll": "1.010030", "counts": [17, 0, 23, 0, 0, 0, 0]}, {"model": "full-17081", "split": "confirmation", "newNll": "1.985470", "oldNll": "0.972328", "counts": [18, 0, 22, 0, 0, 0, 0]}, {"model": "full-17082", "split": "validation", "newNll": "1.944085", "oldNll": "1.038726", "counts": [21, 0, 19, 0, 0, 0, 0]}, {"model": "full-17082", "split": "confirmation", "newNll": "1.976805", "oldNll": "1.011473", "counts": [22, 0, 18, 0, 0, 0, 0]}, {"model": "full-17083", "split": "validation", "newNll": "1.972639", "oldNll": "1.007622", "counts": [23, 0, 17, 0, 0, 0, 0]}, {"model": "full-17083", "split": "confirmation", "newNll": "1.988999", "oldNll": "0.976365", "counts": [26, 0, 14, 0, 0, 0, 0]}, {"model": "lora-17081", "split": "validation", "newNll": "2.204937", "oldNll": "1.002448", "counts": [17, 0, 23, 0, 0, 0, 0]}, {"model": "lora-17081", "split": "confirmation", "newNll": "2.224202", "oldNll": "0.976117", "counts": [17, 0, 23, 0, 0, 0, 0]}, {"model": "lora-17082", "split": "validation", "newNll": "2.201190", "oldNll": "1.017109", "counts": [17, 0, 23, 0, 0, 0, 0]}, {"model": "lora-17082", "split": "confirmation", "newNll": "2.211486", "oldNll": "0.992090", "counts": [16, 0, 24, 0, 0, 0, 0]}, {"model": "lora-17083", "split": "validation", "newNll": "2.205507", "oldNll": "0.987524", "counts": [18, 0, 22, 0, 0, 0, 0]}, {"model": "lora-17083", "split": "confirmation", "newNll": "2.225724", "oldNll": "0.954978", "counts": [18, 0, 22, 0, 0, 0, 0]}]
 for(const state of states){
  await w.getByRole('combobox',{name:'模型条件',exact:true}).selectOption(state.model)
  await w.getByRole('combobox',{name:'材料角色',exact:true}).selectOption(state.split)
  const actual=await w.locator('.cap-values strong').allTextContents()
  assert(actual[0]===state.newNll&&actual[1]===state.oldNll,'content NLL '+state.model+state.split)
  const counts=(await w.locator('.cap-outcomes strong').allTextContents()).map(Number)
  assert(JSON.stringify(counts)===JSON.stringify(state.counts),'outcome counts')
  const record=JSON.parse(await w.locator('.cap-record pre').textContent()).record
  assert(record.model===state.model&&record.split===state.split&&record.newResult.generation.counts.correct===0,'current record')
  checks.push({model:state.model,split:state.split,nll:actual,counts})
  if(state.split==='validation'&&['base','full-17081','lora-17081'].includes(state.model))await capture(w,'outcomes-'+state.model)
 }
 await w.getByRole('button',{name:'复位本例',exact:true}).click()
 const model=w.getByRole('combobox',{name:'模型条件',exact:true});await model.focus();await model.press('End')
 assert(await model.inputValue()==='lora-17083','native keyboard select')
 await w.getByRole('button',{name:'复位本例',exact:true}).click()
 assert(await model.inputValue()==='full-17081','reset')
 return {passed:page.capabilityQA.errors.length===0&&page.capabilityQA.failedRequests.length===0&&page.capabilityQA.badResponses.length===0,checks,shots,diagnostics:page.capabilityQA}
 }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.capabilityQA}}
}