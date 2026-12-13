async page=>{
  const {site,slug,work,mode}=__CONFIG__
  const root=site+slug
  const errors=[],visits=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await page.goto(root+'#check-your-run',{waitUntil:'domcontentloaded',timeout:60000})
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
    const h=page.locator('main h3#check-your-run')
    await h.waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(550)
    const sizes=[]
    for(const px of [16,19,22]){
      const size=await h.evaluate((heading,px)=>{
        const root=document.documentElement
        root.style.setProperty('--ev-doc-font-size',px+'px')
        const list=[...document.querySelectorAll('main pre')].filter(n=>n.textContent.includes('58-policy-gradient-tree'))
        const checks=list.map(pre=>{
          const scroll=pre.scrollWidth>pre.clientWidth+1
          const x=pre.scrollLeft
          pre.scrollLeft=pre.scrollWidth
          const reached=Math.abs(pre.scrollWidth-pre.clientWidth-pre.scrollLeft)<=1
          pre.scrollLeft=x
          return {scroll,reached:!scroll||reached}
        })
        return {width:root.scrollWidth,font:getComputedStyle(heading.nextElementSibling).fontSize,checks}
      },px)
      sizes.push(size)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    const file=mode+'-commands-'+width+'.png'
    await h.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-108,behavior:'instant'}))
    await page.waitForTimeout(220)
    await page.screenshot({path:work+'/'+file})
    const text=await h.evaluate(heading=>({
      title:heading.innerText.replace(/\u200b/g,'').trim(),
      blocks:[...document.querySelectorAll('main pre code')].filter(n=>n.textContent.includes('58-policy-gradient-tree')).map(n=>n.textContent.trim()),
      advice:[...document.querySelectorAll('main p')].filter(n=>n.textContent.includes('3.12.10')||n.textContent.includes('3.12.14')).map(n=>n.innerText.trim())
    }))
    visits.push({width,file,sizes,...text})
  }
  return {visits,errors}
}
