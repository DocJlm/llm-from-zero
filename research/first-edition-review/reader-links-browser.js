async page=>{
  const {work,base,mode,cases} = __CONFIG__
  const failures=[], visits=[], outbound=[]
  page.on('pageerror',e=>failures.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text())) failures.push(m.text())})
  page.on('response',r=>{if(r.status()>=400)failures.push([r.status(),r.url()])})
  await page.route('**/*',async route=>{
    if(route.request().url().startsWith(base))return route.continue()
    outbound.push(route.request().url().split('?')[0])
    await route.abort()
  })
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:850})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    for(const {slug,urls,count,phrase} of cases){
      await page.goto(base+'zh-cn/'+slug,{waitUntil:'domcontentloaded',timeout:60000})
      await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
      const panel=page.locator('details.source-list')
      const summary=panel.locator('summary')
      await summary.waitFor({state:'attached'})
      await page.evaluate(()=>document.fonts.ready.then(()=>true))
      if(phrase&&!await page.locator('main').getByText(phrase,{exact:false}).count())throw Error(slug+' missing text')
      if(await panel.evaluate(n=>n.open))throw Error('unexpected panel state')
      await summary.focus()
      await page.keyboard.press('Enter')
      await panel.locator('a').first().waitFor({state:'visible'})
      await page.keyboard.press('Tab')
      let filter=null
      if(count>8){
        const box=panel.getByRole('searchbox',{name:'筛选本页资料'})
        if(!await box.evaluate(el=>el===document.activeElement))throw Error('expected search focus')
        await box.fill('Upper9527')
        const hit=panel.locator('a')
        await panel.getByRole('status').waitFor()
        filter={hits:await hit.count(),href:await hit.first().getAttribute('href')}
        if(filter.hits!==1||!urls.includes(filter.href))throw Error('filter result')
        await box.press('Escape')
        if(await box.inputValue()||!await box.evaluate(el=>el===document.activeElement))throw Error('filter reset')
        await page.keyboard.press('Tab')
      }
      const first=await panel.locator('a').first().evaluate(a=>a===document.activeElement)
      if(!first||await panel.locator('a').count()!==count)throw Error(slug+' panel focus / count')
      const checked=[]
      for(const url of urls){
        const link=page.locator('a[href="'+url+'"]')
        if(await link.count()!==1)throw Error(slug+' '+url+' count '+await link.count())
        await link.focus()
        await link.evaluate(node=>node.scrollIntoView({behavior:'instant',block:'center'}))
        await page.waitForTimeout(120)
        const check=await link.evaluate(a=>{
          const rects=[...a.getClientRects()].filter(r=>r.width&&r.height)
          const visible=rects.some(r=>{
            const el=document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2)
            return el&&el.closest('a')===a
          })
          return {href:a.getAttribute('href'),source:!!a.closest('details.source-list'),
            text:a.innerText.trim(),focused:a===document.activeElement,
            contained:rects.every(r=>r.left>=-1&&r.right<=innerWidth+1),visible,
            target:a.target,rel:a.rel,outline:getComputedStyle(a).outlineStyle}
        })
        if(!check.contained||!check.visible||!check.focused||check.href!==url)throw Error(JSON.stringify({slug,width,check}))
        checked.push(check)
      }
      const sizes=await page.evaluate(()=>{
        const root=document.documentElement
        const data=[16,22].map(px=>{
          root.style.setProperty('--ev-doc-font-size',px+'px')
          return [px,root.scrollWidth,getComputedStyle(document.querySelector('main p')).fontSize]
        })
        root.style.removeProperty('--ev-doc-font-size')
        return data
      })
      if(sizes.some(s=>s[1]>width+1))throw Error(JSON.stringify({slug,width,sizes}))
      const screenshot=mode+'-'+slug.split('/').pop()+'-'+width+'.png'
      await page.waitForTimeout(160)
      await page.screenshot({path:work+'/'+screenshot})
      await summary.focus()
      await page.keyboard.press('Space')
      await page.waitForFunction(()=>!document.querySelector('details.source-list').open)
      const dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
      visits.push({slug,width,dark,screenshot,checked,sizes,count,first,filter})
    }
  }
  return {visits,failures,outbound}
}
