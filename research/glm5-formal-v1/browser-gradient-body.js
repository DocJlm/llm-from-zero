async page => {
 const states=__STATES__,root=page.locator('.glm5-lab[data-glm5-mode="gradient"]'),shots=[]
 const fmt=v=>Math.abs(v)<.0000005?'0':String(Number(v.toFixed(6))),direction=v=>Math.abs(v)<1e-12?'不变':v>0?'提高概率 ↑':'降低概率 ↓'
 let numbers=0,conditions=0
 for(const s of states){
  await root.getByLabel('当前动作概率 p',{exact:true}).fill(String(s.p))
  await root.getByLabel('概率比 r',{exact:true}).selectOption(String(s.r))
  await root.getByLabel('优势 A',{exact:true}).selectOption(String(s.a))
  if((await root.locator('[data-value="q"]').innerText())!==fmt(s.q))throw new Error('q')
  numbers++
  for(const row of s.rows){
   const el=root.locator(`[data-method="${row.mode}"]`)
   for(const [col,key] of [['objective','objective'],['gradient','gradient'],['after','after_one_ascent_step']]){
    const text=await el.locator(`[data-col="${col}"]`).innerText();if(text!==fmt(row[key]))throw new Error(`${s.p}/${s.r}/${s.a}/${row.mode}/${col}: ${text} != ${fmt(row[key])}`);numbers++
   }
   if(await el.locator('[data-col="direction"]').innerText()!==direction(row.gradient))throw new Error('direction');conditions++
  }
  if(await root.locator('[data-value="inside"]').innerText()!==(s.inside?'保留':'归零'))throw new Error('inside');conditions++
  const c=await root.locator('[data-value="condition"]').innerText();if(!c.includes(s.inside?'前向相同':'包括边界'))throw new Error('condition');conditions++
 }
 async function shot(name,target=root){await page.mouse.move(1,1);await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const file='output/playwright/glm5-formal/'+name+'.png';await page.screenshot({path:file});shots.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow '+name)}
 await root.getByRole('button',{name:'复位本例',exact:true}).click();await shot('gradient-default')
 await shot('gradient-table',root.locator('.g5-scroll'))
 for(const value of ['', 'NaN','.5','0']){await root.getByLabel('当前动作概率 p',{exact:true}).fill(value);if(!(await root.getByRole('alert').innerText()).includes('0.01至0.49'))throw new Error('invalid');if(await root.locator('table').count()!==0)throw new Error('stale result')}
 await shot('gradient-invalid')
 await root.getByRole('button',{name:'p = 0.4',exact:true}).click();if(await root.getByLabel('当前动作概率 p',{exact:true}).inputValue()!=='0.4')throw new Error('preset')
 await root.getByRole('button',{name:'复位本例',exact:true}).click();await page.setViewportSize({width:390,height:844});await shot('gradient-390')
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'));await shot('gradient-320-dark-table',root.locator('.g5-scroll'))
 const scroll=root.getByRole('region',{name:'五种目标与梯度对照，可横向滚动',exact:true});await scroll.focus();await scroll.press('End');await scroll.press('ArrowRight');
 const horizontal=await scroll.evaluate(el=>({left:el.scrollLeft,width:el.scrollWidth,client:el.clientWidth}));if(horizontal.left<=0)throw new Error('keyboard horizontal scroll')
 await shot('gradient-320-dark-right',scroll)
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await root.getByRole('button',{name:'复位本例',exact:true}).click()
 return {passed:true,states:states.length,numeric_checks:numbers,condition_checks:conditions,invalid_inputs:4,preset_and_reset:true,horizontal,screenshots:shots}
}
