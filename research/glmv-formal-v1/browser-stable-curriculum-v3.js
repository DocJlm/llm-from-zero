async page => {
 const root=page.locator('.glmv-lab');await page.mouse.move(1,1)
 await root.getByLabel('查看哪轮观测后的预算',{exact:true}).selectOption('5')
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'})
 await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
 await root.locator('h4').evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100))
 await page.mouse.move(1,1)
 await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'))
 const file='output/playwright/glmv-formal/curriculum-v3-320-ema.png';await page.screenshot({path:file})
 if(await root.locator('[data-value="ratio"]').innerText()!=='5')throw new Error('EMA ratio')
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 return {passed:true,screenshots:[file],wait_policy:'finite transitions only; neutral pointer avoids progress-arrow hover loop'}
}
