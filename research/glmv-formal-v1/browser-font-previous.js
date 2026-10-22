async page => {
 await page.mouse.move(1,1)
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 await page.evaluate(()=>scrollTo(0,0));await page.evaluate(()=>document.fonts.ready)
 // The browser warning is delayed, so keep this loaded document alive past its timer.
 await page.waitForTimeout(6500)
 const value=await page.evaluate(()=>({url:location.href,title:document.title,root:getComputedStyle(document.documentElement).getPropertyValue('--vp-font-family-base'),
  body:getComputedStyle(document.body).fontFamily,loaded:[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family),
  fontPreloads:[...document.querySelectorAll('link[rel="preload"][as="font"]')].map(e=>e.href),
  hasFontResource:performance.getEntriesByType('resource').some(e=>/inter-roman-latin\..*woff2/.test(e.name)),
  overflow:document.documentElement.scrollWidth>document.documentElement.clientWidth+1}))
 if(value.fontPreloads.length||value.overflow||!value.body.includes('Inter')||!value.loaded.includes('Inter'))throw new Error('font delivery regression '+JSON.stringify(value))
 const file='output/playwright/glmv-formal/font-final-previous.png';await page.screenshot({path:file})
 return {passed:true,...value,screenshots:[file],wait_ms:6500}
}
