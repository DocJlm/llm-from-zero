async page => {
 const expected=__STATES__,mode=__MODE__,root=page.locator('.glm45-reward-lab'),screenshots=[]
 if(await root.getAttribute('data-reward-mode')!==mode)throw new Error('wrong interaction')
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 async function shot(name,target){await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const file='output/playwright/glm45-formal/'+name+'.png';await page.screenshot({path:file});screenshots.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow '+name)}
 let numericChecks=0,conditionChecks=0
 async function number(locator,want){const text=await locator.innerText(),got=Number(text);if(!Number.isFinite(got)||Math.abs(got-want)>.00000051)throw new Error(JSON.stringify({text,want}));numericChecks++}
 for(const state of expected){
  await root.getByLabel('教学案例',{exact:true}).selectOption(state.id)
  await root.getByLabel('参数theta起点',{exact:true}).fill(String(state.theta))
  const check=root.getByRole('checkbox')
  if(state.id==='environment_padding')await check.setChecked(state.includeEnvironment)
  else if(!await check.isDisabled())throw new Error('environment switch not disabled')
  await root.evaluate(el=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))))
  await number(root.locator('[data-value="reward-mean"]'),state.rewardMean);await number(root.locator('[data-value="centered-mean"]'),0)
  for(const key of ['sequence','token']){const box=root.locator('[data-reduction="'+key+'"]'),cpu=state.cpu[key];for(const [field,want] of [['gradient',cpu.autograd_gradient],['objective',cpu.objective_before],['after',cpu.theta_after]])await number(box.locator('[data-value="'+field+'"]'),want)}
  for(const row of state.rows){const tr=root.locator('[data-trace="'+row.index+'"]');for(const [field,key] of [['reward','reward'],['advantage','advantage'],['length','length'],...(mode==='reduction'?[['sequence','sequenceGradient'],['token','tokenGradient']]:[])])await number(tr.locator('[data-col="'+field+'"]'),row[key])}
  const condition=await root.locator('[data-value="condition"]').innerText();if(!condition.includes('计入'+state.total+'步')||!condition.includes(state.includeEnvironment?'故意的错误对照':'不计入求和'))throw new Error('mask explanation');conditionChecks++
 }
 await shot(mode+'-wrong-environment',root.locator('.gr-comparison'))
 await root.getByRole('button',{name:'复位本例',exact:true}).click();await shot(mode+'-controls',root)
 await shot(mode+'-comparison',root.locator('.gr-centered'))
 await root.getByLabel('参数theta起点',{exact:true}).fill('')
 if(!await root.getByRole('alert').isVisible()||await root.locator('.gr-comparison').count())throw new Error('blank input silently calculated')
 await shot(mode+'-invalid',root.getByRole('alert'))
 await root.getByLabel('参数theta起点',{exact:true}).fill('9');if(!await root.getByRole('alert').isVisible())throw new Error('out of range accepted')
 await root.getByRole('button',{name:'0.4',exact:true}).focus();await page.keyboard.press('Enter')
 if(await root.getByLabel('参数theta起点',{exact:true}).inputValue()!=='0.4'||await root.getByRole('alert').count())throw new Error('keyboard preset')
 await root.getByRole('button',{name:'复位本例',exact:true}).click()
 await page.setViewportSize({width:390,height:844});await shot(mode+'-390-controls',root);await shot(mode+'-390-comparison',root.locator('.gr-comparison'))
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
 await shot(mode+'-320-dark-table',root.locator('.gr-scroll'))
 const horizontal=await root.locator('.gr-scroll').evaluate(el=>{el.scrollLeft=el.scrollWidth;return {left:el.scrollLeft,width:el.scrollWidth,client:el.clientWidth}})
 if(mode==='reduction'&&horizontal.left<=0)throw new Error('expected narrow table scrolling')
 await shot(mode+'-320-dark-table-right',root.locator('.gr-scroll'))
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 return {passed:true,mode,states:expected.length,numericChecks,conditionChecks,blank_and_range_refused:true,keyboard_preset:true,horizontal,screenshots}
}
