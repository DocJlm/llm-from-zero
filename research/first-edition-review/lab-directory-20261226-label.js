async page=>{
 const {url,out}=__CONFIG__
 await page.setViewportSize({width:320,height:860})
 await page.emulateMedia({reducedMotion:'reduce'})
 await page.goto(url)
 const box=page.locator('#filter-paper')
 await box.waitFor()
 await page.waitForTimeout(550)
 const settings=page.getByRole('button',{name:'阅读设置',exact:true})
 await settings.click()
 await page.getByRole('slider',{name:/字号/}).press('End')
 await settings.click()
 await page.waitForFunction(()=>getComputedStyle(document.querySelector('.vp-doc p')).fontSize==='22px')
 await page.evaluate(()=>document.fonts.ready.then(()=>true))
 const rows=[]
 for(const width of [320,360,375,390,414,768,960,1024,1280]){
   await page.setViewportSize({width,height:860})
   await page.waitForTimeout(450)
   const observation=await box.evaluate(el=>{
    const css=getComputedStyle(el)
    const available=el.clientWidth-parseFloat(css.paddingLeft)-parseFloat(css.paddingRight)
    const probe=document.createElement('span')
    probe.style.cssText='position:absolute;visibility:hidden;white-space:pre'
    probe.style.font=getComputedStyle(el,'::placeholder').font
    document.body.append(probe)
    const length=s=>{probe.textContent=s;return Math.ceil(probe.getBoundingClientRect().width)}
    const old=length('带读主题、原文题名或编号')
    const proposed='题名或编号'
    const current=length(proposed)
    probe.remove()
    if(el.placeholder!==proposed)throw Error('placeholder mismatch')
    if(document.documentElement.scrollWidth>innerWidth+1)throw Error('page overflow')
    return {available,old,current}
   })
   rows.push({width,...observation})
   if(width===320)await page.locator('.directory-filter').screenshot({path:out+'/short-label.png'})
 }
 await box.fill('arXiv:2304.01373')
 await page.waitForFunction(()=>document.querySelectorAll('main a.directory-chapter').length===1)
 const hit=await page.locator('main a.directory-chapter').getAttribute('href')
 if(!hit.endsWith('/papers/pythia'))throw Error(hit)
 return {rows,hit}
}
