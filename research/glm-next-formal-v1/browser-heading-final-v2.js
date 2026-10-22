async page => {
 await page.setViewportSize({width:1365,height:1000})
 await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'})
 await page.goto('http://127.0.0.1:4198/llm-from-zero/zh-cn/models/glm51-glm52')
 await page.waitForLoadState('networkidle')
 await page.evaluate(()=>{document.documentElement.classList.remove('dark');scrollTo({top:0,behavior:'instant'})})
 await page.waitForFunction(()=>{const el=document.querySelector('.vp-doc h1');return el&&el.getBoundingClientRect().top>=64&&el.getBoundingClientRect().top<400})
 await page.mouse.move(1,1)
 const screenshot='output/playwright/glm-next-formal/final-v2/model-heading-v2.png'
 await page.screenshot({path:screenshot})
 const heading=await page.locator('.vp-doc h1').innerText(),top=await page.locator('.vp-doc h1').evaluate(e=>e.getBoundingClientRect().top)
 if(top<64||top>=400)throw new Error('heading moved after capture')
 return {passed:true,heading,top,screenshot,audit:page.__glmnextAudit,correction:'Earlier model-heading image captured restored reading position; this uses settled navigation and verified heading bounds.'}
}
