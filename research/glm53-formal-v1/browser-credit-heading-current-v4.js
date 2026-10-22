async page => {
 if(!page.url().endsWith('/labs/sao-credit'))throw new Error('Unexpected current route')
 await page.keyboard.press('Control+Home')
 await page.waitForFunction(()=>scrollY<1)
 await page.evaluate(async()=>{await document.fonts.ready;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))})
 const path='output/playwright/glm53-formal/final-v4/credit-heading-desktop-final.png'
 await page.screenshot({path,animations:'disabled'})
 const report={path,scrollY:await page.evaluate(()=>scrollY),headingTop:await page.locator('.vp-doc h1').evaluate(el=>el.getBoundingClientRect().top),command:await page.locator('.vp-doc pre code').first().innerText()}
 if(report.scrollY!==0||report.headingTop<80||report.headingTop>500)throw new Error('Capture moved '+JSON.stringify(report))
 report.passed=true;page.__glm53Audit.headingRecapture=report;return report
}
