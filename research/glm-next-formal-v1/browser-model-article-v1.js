async page => {
 await page.goto('http://127.0.0.1:4198/llm-from-zero/zh-cn/models/glm51-glm52');
 const kind="model",screenshots=[],answers=[]
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 async function shot(name,target){await page.mouse.move(1,1);await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const file='output/playwright/glm-next-formal/final-v2/'+name+'.png';await page.mouse.move(1,1);await page.screenshot({path:file});screenshots.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('article overflow '+name)}
 await shot(kind+'-heading',page.locator('.vp-doc h1'))
 const target=page.locator('.vp-doc h2').nth(5)
 await shot(kind+'-evidence',target)
 for(const d of await page.locator('.vp-doc details').all()){await d.locator('summary').click();if(await d.getAttribute('open')===null)throw new Error('answer closed');answers.push((await d.innerText()).length)}
 if(answers.length!==6||answers.some(n=>n<30))throw new Error('answers missing')
 await shot(kind+'-answers',page.locator('.vp-doc details').first())
 const formulas=await page.locator('.vp-doc .katex').count();if(formulas!==(kind==='paper'?4:0))throw new Error('formula count')
 if(kind==='paper')await shot('paper-formula',page.locator('.vp-doc .katex-display').first())
 await page.setViewportSize({width:390,height:844});await shot(kind+'-390-evidence',target)
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
 await shot(kind+'-320-dark',target)
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 return {passed:true,kind,answers,formulas,screenshots}
}
