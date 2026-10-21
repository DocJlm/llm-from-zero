async page => {
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 const screenshots=[],answers=[]
 async function shot(name,target){await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const file='output/playwright/chatglm-formal-final/'+name+'.png';await page.screenshot({path:file});screenshots.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('model page overflow')}
 await shot('model-heading',page.locator('.vp-doc h1'));await shot('model-versions',page.locator('.vp-doc table').first())
 for(const d of await page.locator('.vp-doc details').all()){await d.locator('summary').click();if(await d.getAttribute('open')===null)throw new Error('model answer closed');answers.push((await d.innerText()).length)}
 if(answers.length!==6||answers.some(n=>n<60))throw new Error('model answer missing')
 await shot('model-answers',page.locator('.vp-doc details').first())
 await page.setViewportSize({width:390,height:844});await shot('model-390-versions',page.locator('.vp-doc table').first())
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'));await shot('model-320-dark-config',page.locator('.vp-doc table').nth(1))
 const table=page.locator('.vp-doc table').nth(1),horizontal=await table.evaluate(el=>{el.scrollLeft=el.scrollWidth;return {left:el.scrollLeft,width:el.scrollWidth,client:el.clientWidth}});await shot('model-320-dark-config-right',table)
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 return {passed:true,answers,configuration_table_scroll:horizontal,screenshots}
}
