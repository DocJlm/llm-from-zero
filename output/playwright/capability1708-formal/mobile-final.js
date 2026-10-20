async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)}, checks=[],shots=[]
 const capture=async(w,name)=>{const viewport=page.viewportSize(),box=await w.boundingBox();await page.setViewportSize({width:viewport.width,height:Math.ceil(box.height)+180});await w.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-130,behavior:'instant'}));const path='output/playwright/capability1708-formal/final-clean-'+name+'.png';await w.screenshot({path,animations:'disabled'});shots.push(path);await page.setViewportSize(viewport)}
 try{

 const menu=page.getByRole('button',{name:'mobile navigation',exact:true});if(await menu.count()&&await menu.getAttribute('aria-expanded')==='true')await menu.click();
 const outcome=page.locator('[data-capability-mode="outcomes"]'),retention=page.locator('[data-capability-mode="retention"]')
 for(const [width,scheme] of [[390,'light'],[320,'dark']]){
  await page.setViewportSize({width,height:844})
  if(await page.evaluate(()=>document.documentElement.classList.contains('dark'))!==(scheme==='dark')){await menu.click();await page.getByRole('switch',{name:scheme==='dark'?'切换为深色':'切换为浅色',exact:true}).click();await menu.click()}
  await outcome.getByRole('combobox',{name:'模型条件',exact:true}).selectOption('lora-17083')
  await outcome.getByRole('combobox',{name:'材料角色',exact:true}).selectOption('confirmation')
  const ratio=await outcome.locator('.cap-answer-status>strong').evaluate(e=>({height:e.getBoundingClientRect().height,line:parseFloat(getComputedStyle(e).lineHeight),font:getComputedStyle(e).fontSize}));assert(ratio.height<=ratio.line+2,'score ratio remains one line');checks.push({width,ratio});await capture(outcome,'mobile-'+width+'-'+scheme+'-outcomes');await outcome.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-120,behavior:'instant'}));const actualShot='output/playwright/capability1708-formal/final-viewport-'+width+'-'+scheme+'.png';await page.screenshot({path:actualShot,animations:'disabled'});shots.push(actualShot)
  await retention.getByRole('button',{name:'复位本例',exact:true}).click()
  await retention.locator('button[data-cell="lost"]').click()
  await capture(retention,'mobile-'+width+'-'+scheme+'-lost')
  await retention.locator('.cap-originals summary').first().click()
  assert(await retention.locator('.cap-originals details[open]').count()===1,'raw IDs details')
  await capture(retention,'mobile-'+width+'-'+scheme+'-raw')
  await retention.locator('.cap-originals summary').first().click()
  await retention.getByRole('combobox',{name:'材料角色',exact:true}).selectOption('validation')
  await retention.locator('button[data-cell="kept"]').click()
  await capture(retention,'mobile-'+width+'-'+scheme+'-empty')
  const layout=await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,widgets:[...document.querySelectorAll('.cap-lab')].map(e=>({client:e.clientWidth,scroll:e.scrollWidth}))}))
  assert(layout.scroll<=width&&layout.widgets.every(x=>x.scroll<=x.client),'no page or widget overflow')
  checks.push({width,scheme,layout})
 }
 await page.setViewportSize({width:1440,height:1000})
 if(await page.evaluate(()=>document.documentElement.classList.contains('dark')))await page.getByRole('switch',{name:'切换为浅色',exact:true}).click()
 await outcome.getByRole('button',{name:'复位本例',exact:true}).click()
 await retention.getByRole('button',{name:'复位本例',exact:true}).click()
 return {passed:page.capabilityQA.errors.length===0&&page.capabilityQA.failedRequests.length===0&&page.capabilityQA.badResponses.length===0,checks,shots,diagnostics:page.capabilityQA}
 }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.capabilityQA}}
}