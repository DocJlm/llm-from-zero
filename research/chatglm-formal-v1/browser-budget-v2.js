async page => {
 const panel=page.locator('[data-context-mode="budget"]'),states=[],screenshots=[]
 const presets=[['128k-fit',128000,131072,3072,128000,0,'通过','通过'],['128k-tokenizer-over-by-one',128001,131072,3071,128000,-1,'通过','超出'],['1m-tokenizer-fit',1024000,1048576,24576,1024000,0,'通过','通过'],['1m-config-fit-tokenizer-over',1048576,1048576,0,1024000,-24576,'通过','超出']]
 const digits=s=>Number(s.replaceAll(',',''))
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 for(const c of presets){
  await panel.getByRole('combobox',{name:'载入预算案例',exact:true}).selectOption(c[0])
  const total=digits((await panel.locator('[data-value="total"]').innerText()).replace(' token',''))
  const rows=await panel.locator('tbody tr').evaluateAll(rows=>rows.map(r=>[...r.querySelectorAll('td')].map(c=>c.textContent.trim())))
  if(total!==c[1]||digits(rows[0][0])!==c[2]||digits(rows[0][1])!==c[3]||digits(rows[1][0])!==c[4]||digits(rows[1][1])!==c[5]||rows[0][2]!==c[6]||rows[1][2]!==c[7])throw new Error('budget case '+c[0])
  states.push({id:c[0],total,rows})
 }
 async function shot(name,target=panel){await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const file='output/playwright/chatglm-formal-final/'+name+'.png';await page.screenshot({path:file});screenshots.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow')}
 await shot('budget-1m-desktop');await shot('budget-1m-table',panel.locator('.cc-scroll'))
 const prompt=panel.getByRole('spinbutton',{name:'完整提示token数',exact:true}),output=panel.getByRole('spinbutton',{name:'输出预留token数',exact:true}),invalid=[]
 for(const value of ['', '-1','1.5','16777217']){await prompt.fill(value);if(!await panel.getByRole('alert').isVisible()||await panel.locator('table').count()!==0||await prompt.getAttribute('aria-invalid')!=='true')throw new Error('invalid input '+value);invalid.push(value)}
 await shot('budget-invalid-desktop')
 await panel.getByRole('button',{name:'复位本例'}).click();await prompt.fill('0');await output.fill('0');if((await panel.locator('[data-value="total"]').innerText())!=='0 token')throw new Error('zero budget')
 await prompt.fill('131072');await output.fill('1');if(await panel.locator('[data-row="model"] [data-col="fits"]').innerText()!=='超出')throw new Error('model exceed')
 await panel.getByRole('button',{name:'复位本例'}).click();await prompt.focus();await prompt.press('ArrowUp');if(await prompt.inputValue()!=='127745'||await panel.locator('[data-row="guard"] [data-col="fits"]').innerText()!=='超出')throw new Error('keyboard one extra')
 await page.setViewportSize({width:390,height:844});await shot('budget-390-controls');await shot('budget-390-table',panel.locator('.cc-scroll'))
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'));await shot('budget-320-dark-controls');await shot('budget-320-dark-table',panel.locator('.cc-scroll'))
 const region=panel.getByRole('region',{name:'长度声明与余量对照，可横向滚动'});await region.focus();for(let i=0;i<10;i++)await region.press('ArrowRight');const scroll=await region.evaluate(el=>({left:el.scrollLeft,client:el.clientWidth,width:el.scrollWidth}));if(scroll.width>scroll.client&&scroll.left===0)throw new Error('horizontal keyboard scroll');await shot('budget-320-dark-table-right',region)
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await panel.getByRole('button',{name:'复位本例'}).click()
 return {passed:true,preset_states:states,numeric_fields:states.length*5,invalid_inputs:invalid,zero_case:true,over_model_case:true,keyboard_increment:true,horizontal_keyboard:scroll,screenshots}
}
