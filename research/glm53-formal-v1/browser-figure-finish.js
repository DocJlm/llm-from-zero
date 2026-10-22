async page => {
 const overlay=page.locator('.viewer-container'),img=overlay.locator('img:visible').first()
 const before=await img.boundingBox()
 await overlay.getByRole('button',{name:'放大',exact:true}).focus();await overlay.getByRole('button',{name:'放大',exact:true}).press('Enter')
 await page.waitForFunction(width=>{const img=document.querySelector('.viewer-canvas img');return img&&img.getBoundingClientRect().width>width+1},before.width)
 const after=await img.boundingBox()
 const path='output/playwright/glm53-formal/final-v2/figure-zoom-desktop.png';await page.screenshot({path})
 await page.keyboard.press('Escape');await overlay.waitFor({state:'hidden'})
 const report={passed:true,keyboardZoom:true,escapeCloses:true,before,after,screenshots:[path]}
 page.__glm53Audit.figure=report;return report
}
