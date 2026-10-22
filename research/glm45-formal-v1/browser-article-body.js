async page => {
 const kind=__KIND__,screenshots=[],answers=[]
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 async function shot(name,target){await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const file='output/playwright/glm45-formal/'+name+'.png';await page.screenshot({path:file});screenshots.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('article overflow '+name)}
 await shot(kind+'-heading',page.locator('.vp-doc h1'))
 const tables=page.locator('.vp-doc table');await shot(kind+'-evidence-table',tables.last())
 for(const d of await page.locator('.vp-doc details').all()){await d.locator('summary').click();if(await d.getAttribute('open')===null)throw new Error('answer closed');answers.push((await d.innerText()).length)}
 if(answers.length!==6||answers.some(n=>n<30))throw new Error('answers missing')
 await shot(kind+'-answers',page.locator('.vp-doc details').first())
 const formulas=await page.locator('.vp-doc .katex').count();if(formulas!==(kind==='paper'?4:0))throw new Error('formula count')
 if(kind==='paper')await shot('paper-printed-formula',page.locator('.vp-doc .katex-display').first())
 await page.setViewportSize({width:390,height:844});await shot(kind+'-390-table',tables.last())
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
 const target=tables.last();const horizontal=await target.evaluate(el=>{el.scrollLeft=el.scrollWidth;return {left:el.scrollLeft,width:el.scrollWidth,client:el.clientWidth}})
 await shot(kind+'-320-dark-table',target)
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 return {passed:true,kind,answers,formulas,horizontal,screenshots}
}
