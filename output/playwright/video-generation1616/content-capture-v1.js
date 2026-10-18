async (page) => {
  const report={passed:false,scope:'content screenshots in taller viewports so fixed site navigation stays outside each component; no CSS hidden or changed',screenshots:[]}
  const modes=['joint','clocks','cost','latent','condition','denominator']
  async function capture(mode,width,label){
    const root=page.locator(`[data-video-generation-mode="${mode}"]`)
    await page.setViewportSize({width,height:1000})
    const size=await root.boundingBox();const height=Math.ceil(size.height)+200
    await page.setViewportSize({width,height})
    await root.evaluate(e=>window.scrollTo(0,window.scrollY+e.getBoundingClientRect().top-120))
    const box=await root.boundingBox()
    if(box.y<110 || box.y+box.height>height)throw new Error('Card cannot fit below navigation')
    const path=`output/playwright/video-generation1616/content-${label}-${mode}.png`
    await root.screenshot({path});report.screenshots.push({path,width,height,card_top:box.y,card_height:box.height})
  }
  try{
    for(const mode of modes)await capture(mode,1440,'desktop-light')
    for(const mode of modes)await capture(mode,390,'mobile-light')
    await page.setViewportSize({width:1440,height:1000})
    await page.getByRole('switch',{name:'Switch to dark theme',exact:true}).click();await page.locator('html.dark').waitFor()
    await capture('condition',1440,'desktop-dark')
    await capture('latent',390,'mobile-dark')
    await capture('denominator',320,'narrow-dark')
    await page.setViewportSize({width:1440,height:1000})
    await page.getByRole('switch',{name:'Switch to light theme',exact:true}).click();await page.locator('html:not(.dark)').waitFor()
    report.passed=true
  }catch(error){report.error=String(error.stack)}
  return report
}
