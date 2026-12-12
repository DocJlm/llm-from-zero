async page=>{
  const {root,walks}=__CONFIG__
  const errors=[],checks=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  await page.emulateMedia({reducedMotion:'reduce'})
  const waits={
    1612:{'.diffusion-lab':7,'.cifar-chains details':1,'.denoise-lab canvas[data-job]':1,'.denoise-lab details.scores':1},
    1613:{'.latent-lab':6,'.first-reconstruction details':1,'.conditional-ddim details':1,
          '.denoising-diagnostics img':1,'.denoising-repeats table':1,'.conditional-ddim img':1,'.ddim-steps img':1},
    1614:{'.dit-lab':6,'.dit-probe details':1,'.dit-resume select':1},
    1615:{'.flow-lab .raw-record':6,'.flow-cancel':1,'.flow-points':1}
  }
  for(const {width,direction,start,steps} of walks){
    await page.setViewportSize({width,height:width===360?780:920})
    await page.goto(root+start)
    await page.locator('main h1').first().waitFor()
    await page.waitForTimeout(720)
    const since=await page.evaluate(()=>performance.timeOrigin)
    for(const row of steps){
      const a=page.locator('.pager-link.'+direction)
      await a.press('Enter')
      await page.waitForURL(root+row.slug)
      await page.waitForFunction(s=>Object.entries(s).every(([key,n])=>document.querySelectorAll('main '+key).length>=n),
        waits[row.order],{timeout:18000})
      await page.evaluate(()=>document.fonts.ready.then(()=>true))
      const result=await page.locator('main .vp-doc').evaluate(async (body,selectors)=>{
        const counts=()=>[body.querySelectorAll('img[src]').length,body.querySelectorAll('details').length]
        const before=counts()
        const pics=[]
        for(const img of body.querySelectorAll('img[src]')){
          img.loading='eager'
          await img.decode()
          pics.push([img.getAttribute('src'),img.naturalWidth,img.naturalHeight])
        }
        await new Promise(resolve=>setTimeout(resolve,800))
        return {before,after:counts(),pics,since:performance.timeOrigin,
          math:body.querySelectorAll('.katex').length,display:body.querySelectorAll('.katex-display').length,
          overflow:document.documentElement.scrollWidth-innerWidth,mathErrors:body.querySelectorAll('.katex-error').length,
          loaded:Object.fromEntries(Object.keys(selectors).map(key=>[key,body.querySelectorAll(key).length])),
          titles:[...body.querySelectorAll('details > summary')].map(h=>h.textContent.trim())}
      },waits[row.order])
      if(result.since!==since) throw Error('document reload')
      delete result.since
      checks.push({width,direction,order:row.order,...result})
    }
  }
  return {checks,errors}
}
