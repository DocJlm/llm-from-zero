async page => {
 const states=__STATES__,root=page.locator('.glm5-lab[data-glm5-mode="trace"]'),shots=[]
 const fmt=v=>v===null?'无定义':Math.abs(v)<.0000005?'0':String(Number(v.toFixed(6)))
 let numbers=0,conditions=0
 for(const s of states){
  await root.getByLabel('故意只保留文字，再重新分词',{exact:true}).setChecked(s.retokenized)
  await root.getByLabel('轨迹最旧的权重版本',{exact:true}).selectOption(String(s.oldest))
  await root.getByLabel('四条中有效的独立轨迹',{exact:true}).selectOption(String(s.validCount))
  for(const k of ['age','mean','paddedMean','rowsAfter','uniqueAfter']){if(await root.locator(`[data-value="${k}"]`).innerText()!==fmt(s[k]))throw new Error(k);numbers++}
  for(const [k,v] of [['tokens',s.retokenized?'[3, 4]':'[1, 2, 4]'],['rewards','['+s.rewards.join(', ')+']'],['padded',s.rowsAfter?'['+s.padded.join(', ')+']':'整组丢弃'],['stale',s.age>4?'丢弃':'保留']]){if(await root.locator(`[data-value="${k}"]`).innerText()!==v)throw new Error(k);conditions++}
  if(!(await root.locator('[data-value="alignment"]').innerText()).includes(s.retokenized?'无法贴回':'三个位置对齐'))throw new Error('alignment');conditions++
  if(!(await root.locator('[data-value="group"]').innerText()).includes(s.rowsAfter?'独立轨迹数分开':'没有超过半组'))throw new Error('group');conditions++
 }
 async function shot(name,target){await page.mouse.move(1,1);await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const file='output/playwright/glm5-formal/'+name+'.png';await page.screenshot({path:file});shots.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('overflow '+name)}
 await root.getByRole('button',{name:'复位本例',exact:true}).click();await shot('trace-default',root)
 await shot('trace-group',root.locator('.g5-trace-block').nth(2))
 await root.getByLabel('故意只保留文字，再重新分词',{exact:true}).check();await page.setViewportSize({width:390,height:844});await shot('trace-390-mismatch',root)
 await root.getByLabel('轨迹最旧的权重版本',{exact:true}).selectOption('6');await root.getByLabel('四条中有效的独立轨迹',{exact:true}).selectOption('2')
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
 await shot('trace-320-dark-stale',root.locator('.g5-trace-block').nth(1));await shot('trace-320-dark-dropped',root.locator('.g5-trace-block').nth(2))
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await root.getByRole('button',{name:'复位本例',exact:true}).click()
 return {passed:true,states:states.length,numeric_checks:numbers,condition_checks:conditions,reset:true,screenshots:shots}
}
