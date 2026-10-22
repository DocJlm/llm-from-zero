async page => {
 const root=page.locator('.glmv-lab[data-glmv-mode="pool"]'),screenshots=[]
 async function shot(name,target){await target.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const file='output/playwright/glmv-formal/'+name+'.png';await page.screenshot({path:file});screenshots.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('overflow '+name)}
 await page.setViewportSize({width:1365,height:1000});await root.getByRole('button',{name:'复位本例',exact:true}).click();await shot('pool-v2-desktop',root)
 await root.getByLabel('同题回答数 K',{exact:true}).selectOption('8')
 await page.setViewportSize({width:390,height:844})
 const hist=root.locator('.gv-histogram');await hist.focus();await hist.press('ArrowRight');await hist.press('ArrowRight');await page.waitForFunction(()=>document.querySelector('.gv-histogram').scrollLeft>0)
 const baseline=await root.locator('.gv-track').evaluateAll(xs=>xs.map(el=>el.getBoundingClientRect().bottom))
 if(Math.max(...baseline)-Math.min(...baseline)>.1)throw new Error('histogram baseline')
 await shot('pool-v2-390-histogram',hist)
 const keyboardScroll=await hist.evaluate(el=>({left:el.scrollLeft,client:el.clientWidth,width:el.scrollWidth,tabIndex:el.tabIndex}))
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
 const metrics=root.locator('.gv-metrics'),columns=await metrics.evaluate(el=>getComputedStyle(el).gridTemplateColumns)
 if(columns.trim().split(/\s+/).length!==1)throw new Error('metrics should be single column')
 await shot('pool-v2-320-metrics',metrics)
 await root.getByLabel('单份获奖概率 p',{exact:true}).selectOption('0');await shot('pool-v2-320-zero',metrics)
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await root.getByRole('button',{name:'复位本例',exact:true}).click()
 return {passed:true,baseline,keyboardScroll,single_column:columns,screenshots}
}
