async page => {
 const errors=[];page.on('pageerror',e=>errors.push(String(e)))
 await page.setViewportSize({width:390,height:844});await page.emulateMedia({colorScheme:'dark',reducedMotion:'reduce'})
 const box=page.getByRole('checkbox',{name:'显示独立精确检查（不参与选答）',exact:true});await box.check()
 const region=page.locator('[data-proof-selection]'),bottom=region.locator('.branch-metrics')
 await bottom.scrollIntoViewIfNeeded();await bottom.evaluate(el=>scrollTo(0,scrollY+el.getBoundingClientRect().top-180))
 await page.waitForFunction(()=>{const r=document.querySelector('[data-proof-selection] .branch-metrics').getBoundingClientRect();return r.top>=100&&r.bottom<innerHeight-50})
 await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
 const screenshot='output/playwright/maxproof-formal/lab-selection-390-results-v3.png';await page.screenshot({path:screenshot,timeout:15000,animations:'disabled'})
 const geometry=await bottom.evaluate(el=>({top:el.getBoundingClientRect().top,bottom:el.getBoundingClientRect().bottom,text:el.innerText,client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,dark:document.documentElement.classList.contains('dark')}))
 if(errors.length||geometry.scroll>geometry.client+1||!geometry.text.includes('最终是否有效'))throw Error('Detail capture failed')
 return {passed:true,screenshot,geometry,errors}
}
