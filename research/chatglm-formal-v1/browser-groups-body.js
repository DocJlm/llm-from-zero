async page => {
 const panel=page.locator('[data-context-mode="groups"]'),states=[],screenshots=[]
 const expected=REFERENCE_ROWS
 const digits=s=>Number(s.replaceAll(',',''))
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 for(const wanted of expected){
  await panel.getByRole('combobox',{name:'发布配置',exact:true}).selectOption(wanted.id)
  await panel.getByRole('combobox',{name:'比较长度',exact:true}).selectOption(wanted.length)
  await panel.getByRole('combobox',{name:'等长独立请求数',exact:true}).selectOption(String(wanted.batch))
  const actual=await panel.evaluate(el=>({compact:el.querySelector('[data-value="compact"]').textContent.trim(),bytes:el.querySelector('[data-value="compact-bytes"]').textContent.trim(),perQuery:el.querySelector('[data-value="per-query"]').textContent.trim(),factor:el.querySelector('[data-value="factor"]').textContent.trim(),groups:el.querySelector('[data-value="groups"]').textContent.trim(),mapping:[...el.querySelectorAll('.cc-mapping li')].map(x=>Number(x.dataset.group))}))
  if(digits(actual.bytes.replace(' B',''))!==wanted.compactBytes||Number(actual.factor)!==wanted.factor||Number(actual.groups)!==wanted.groups||JSON.stringify(actual.mapping)!==JSON.stringify(wanted.mapping))throw new Error('group accounting '+JSON.stringify({wanted,actual}))
  for(const [text,value] of [[actual.compact,wanted.compactBytes],[actual.perQuery,wanted.perQueryBytes]])if(Number(text.replace(' GiB',''))!==Number((value/2**30).toPrecision(7)))throw new Error('GiB format')
  states.push({id:wanted.id,length:wanted.length,batch:wanted.batch,...actual})
 }
 async function shot(name,target=panel){await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const file='output/playwright/chatglm-formal/'+name+'.png';await page.screenshot({path:file});screenshots.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow')}
 await panel.getByRole('button',{name:'复位本例'}).click();await shot('groups-common-desktop')
 await panel.getByRole('combobox',{name:'比较长度',exact:true}).selectOption('full');await shot('groups-128k-full-desktop')
 await panel.getByRole('combobox',{name:'发布配置',exact:true}).selectOption('glm-4-9b-chat-1m');await shot('groups-1m-full-desktop')
 await page.setViewportSize({width:390,height:844});await shot('groups-390-controls');await shot('groups-390-mapping',panel.locator('.cc-mapping'))
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'));await shot('groups-320-dark-controls');await shot('groups-320-dark-mapping',panel.locator('.cc-mapping'))
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await page.waitForFunction(()=>!document.documentElement.classList.contains('dark'))
 await panel.getByRole('button',{name:'复位本例'}).click();const select=panel.getByRole('combobox',{name:'比较长度',exact:true});await select.focus();await select.press('End');if(await select.inputValue()!=='full')throw new Error('keyboard select');await select.press('Home');if(await select.inputValue()!=='common')throw new Error('keyboard select home')
 const answers=[];for(const d of await page.locator('.vp-doc details').all()){await d.locator('summary').click();if(await d.getAttribute('open')===null)throw new Error('answer closed');answers.push((await d.innerText()).length)}
 if(answers.length!==6||answers.some(n=>n<60)||await page.locator('.vp-doc .katex').count()!==4)throw new Error('paper answer/formula count')
 await shot('paper-heading',page.locator('.vp-doc h1'));await shot('paper-formula',page.locator('.vp-doc .katex-display').first());await shot('paper-answers',page.locator('.vp-doc details').first())
 return {passed:true,states,group_states:states.length,mapping_cells:states.length*32,numeric_fields:states.length*6,keyboard_select:true,answers,formulas:4,screenshots}
}
