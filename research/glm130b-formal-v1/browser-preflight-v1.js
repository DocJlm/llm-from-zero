async page => {
  const panel=page.locator('[data-gradient-mode="gradients"]');const screenshots=[]
  for(const [width,height,name] of [[1365,1000,'pre-final-gradient-desktop'],[390,844,'pre-final-gradient-mobile']]){
    await page.setViewportSize({width,height});await panel.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100))
    await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'))
    const file='output/playwright/glm130b-formal/'+name+'.png';await page.screenshot({path:file});screenshots.push(file)
    if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('horizontal page overflow')
  }
  return {passed:true,scope:'initial build visual preflight; final build still required',screenshots}
}
