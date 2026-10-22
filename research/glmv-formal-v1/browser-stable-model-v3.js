async page => {
 await page.mouse.move(1,1);await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'})
 await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
 const t=page.locator('.vp-doc table')
 const metrics=await t.evaluate(el=>{el.scrollLeft=el.scrollWidth;return {left:el.scrollLeft,width:el.scrollWidth,client:el.clientWidth}})
 await t.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100))
 await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'))
 const file='output/playwright/glmv-formal/model-v3-320-table-right.png';await page.screenshot({path:file})
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 return {passed:metrics.left>0,metrics,screenshots:[file],wait_policy:'finite transitions only; one completed CLI operation before navigation'}
}
