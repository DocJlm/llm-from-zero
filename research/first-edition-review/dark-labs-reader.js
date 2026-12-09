async page=>{
  const {root,theme,pages}=__CONFIG__
  const errors=[],rows=[]
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width:360,height:820})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  for(const [url,selector,property,n] of pages){
    await page.goto(root+'/'+url,{waitUntil:'load'})
    const lab=page.locator(selector)
    await lab.first().waitFor()
    if((await page.locator('html').evaluate(el=>el.classList.contains('dark')))!==(theme==='dark'))throw Error('theme')
    if(await lab.count()!==n)throw Error('mode count '+selector+' '+await lab.count())
    const modes=await lab.evaluateAll((nodes,p)=>nodes.map(el=>({
      mode:el.dataset.generationMode||el.dataset.videoMode,
      accent:getComputedStyle(el).getPropertyValue(p).trim().toLowerCase(),
      wash:getComputedStyle(el).getPropertyValue(p+'-wash').trim()
    })),property)
    if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('overflow '+url)
    rows.push({url,selector,property,modes})
  }
  return {theme,errors,rows}
}
