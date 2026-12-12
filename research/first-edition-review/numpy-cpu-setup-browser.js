async page => {
  const {site,mode,work,targets}=__CONFIG__
  const errors=[],visits=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  await page.emulateMedia({reducedMotion:'reduce'})
  for (const task of targets) {
    await page.setViewportSize({width:320,height:780})
    await page.goto(site+task.slug,{waitUntil:'domcontentloaded',timeout:60000})
    await page.locator('main h1').first().waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(400)
    const box=task.lab===198
      ?page.locator('main li').filter({hasText:'记录初始权重的摘要需要'}).last()
      :page.locator('main pre').filter({hasText:'torch.arange(3).numpy()'}).first()
    await box.waitFor()
    const zip=page.locator('main a[href*="'+task.filename+'"]').first()
    const link=await zip.getAttribute('href')
    const block=await box.evaluate(el=>(el.querySelector('code')&&el.tagName==='PRE'?el.querySelector('code'):el).textContent.trim())
    const widths=[]
    for (const width of [320,390,1280]) {
      await page.setViewportSize({width,height:780})
      await page.waitForTimeout(240)
      await box.evaluate(el=>{el.scrollIntoView({block:'center',behavior:'instant'});el.scrollLeft=0})
      await page.waitForTimeout(160)
      const state=await box.evaluate(el=>{
        const r=el.getBoundingClientRect()
        const point=document.elementFromPoint(Math.round(r.left+r.width/2),Math.round(r.top+r.height/2))
        const extra=el.scrollWidth-el.clientWidth
        el.scrollLeft=el.scrollWidth
        return {viewport:innerWidth,overflow:document.documentElement.scrollWidth-innerWidth,extra,
          right:el.scrollLeft,visible:r.left>=-1 && r.right<=innerWidth+1 && el.contains(point),
          math:document.querySelectorAll('main .katex-error').length}
      })
      widths.push(state)
      if(width===320){
        await box.evaluate(el=>{el.scrollLeft=0})
        await page.screenshot({path:work+'/'+mode+'-'+task.lab+'.png'})
      }
    }
    if(mode==='normal'||task.lab!==122){
      const download=page.waitForEvent('download')
      await zip.press('Enter')
      await (await download).saveAs(work+'/'+mode+'-'+task.lab+'.zip')
    }
    visits.push({lab:task.lab,link,block,widths})
  }
  return {errors,visits}
}
