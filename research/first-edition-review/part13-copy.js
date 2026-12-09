async page=>{
  const {root,out,after}=__CONFIG__
  const errors=[],results=[],positions=[]
  const need=(ok,why)=>{if(!ok)throw Error(why)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width:320,height:900})
  await page.emulateMedia({colorScheme:'dark',reducedMotion:'reduce'})
  await page.addInitScript(()=>{
    window.writes=[]
    Object.defineProperty(navigator,'clipboard',{value:{writeText:async s=>{window.writes.push(s)}}})
  })
  const ring=page.locator('.reading-progress')
  for(const [slug,needle] of [['model-service','--enable-request-id-headers'],['benchmark','gpu-samples.stderr']]){
    await page.goto(root+'/course/13-inference-deployment/'+slug)
    const block=page.locator('main div[class*="language-"]').filter({hasText:needle})
    await block.waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await block.hover()
    await block.locator('button.copy').click()
    await page.waitForFunction(()=>window.writes.length===1)
    results.push({slug,actual:await page.evaluate(()=>window.writes[0])})
  }
  const path=root+'/course/02-computer-python/python-install-environments'
  await page.goto(path)
  const target=page.locator('main div[class*="language-"]').filter({hasText:'python.exe locate_package.py'})
  await target.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  await page.waitForTimeout(300)
  for(const width of [320,360,390,768,959,960,1280,320]){
    await page.setViewportSize({width,height:900})
    await target.evaluate(el=>scrollBy({top:el.getBoundingClientRect().top-innerHeight+90,behavior:'instant'}))
    await ring.waitFor()
    await page.waitForTimeout(160)
    const layout=await target.evaluate(el=>{
      const ring=document.querySelector('.reading-progress')
      const r=ring.getBoundingClientRect(),b=el.getBoundingClientRect()
      const nav=document.querySelector('.VPLocalNav'),n=nav.getBoundingClientRect()
      const hit=x=>r.right>x.left&&r.left<x.right&&r.bottom>x.top&&r.top<x.bottom
      return {width:innerWidth,ring:[r.x,r.y,r.width,r.height],overlap:hit(b),
        inNav:nav.contains(ring)&&r.top>=n.top&&r.bottom<=n.bottom,
        menuHit:[...nav.querySelectorAll('button')].some(a=>hit(a.getBoundingClientRect())),
        reachable:ring.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)),
        fits:document.documentElement.scrollWidth<=innerWidth}
    })
    positions.push(layout)
    if(width===320)await page.screenshot({path:out+'/dock-'+(after?'after':'before')+'.png'})
  }
  return {errors,results,positions}
}
