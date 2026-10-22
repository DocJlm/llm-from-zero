async page => {
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'})
 await page.goto('http://127.0.0.1:4198/llm-from-zero/zh-cn/labs/sao-credit')
 await page.locator('.vp-doc h1').waitFor()
 await page.evaluate(async()=>{await document.fonts.ready;document.documentElement.style.scrollBehavior='auto';scrollTo({top:0,behavior:'instant'});await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))})
 await page.waitForFunction(()=>scrollY===0&&document.querySelector('.vp-doc h1').getBoundingClientRect().top>80&&document.querySelector('.vp-doc h1').getBoundingClientRect().top<500)
 const path='output/playwright/glm53-formal/final-v4/credit-heading-desktop-stable.png'
 await page.screenshot({path,animations:'disabled'})
 const report={passed:true,path,scrollY:await page.evaluate(()=>scrollY),headingTop:await page.locator('.vp-doc h1').evaluate(el=>el.getBoundingClientRect().top),command:await page.locator('.vp-doc pre code').first().innerText()}
 page.__glm53Audit.headingRecapture=report;return report
}
