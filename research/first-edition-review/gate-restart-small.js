async page=>{
  const {root,work,mode}=__CONFIG__
  const ctx=await page.context().browser().newContext({isMobile:true,hasTouch:true,viewport:{width:320,height:710},deviceScaleFactor:2,locale:'zh-CN',colorScheme:'dark',reducedMotion:'reduce'})
  const p=await ctx.newPage(),errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  try{
    await p.goto(root+'labs/index-pool#keep-winner')
    const grid=p.locator('main #keep-winner ~ table').first()
    await grid.waitFor()
    await p.evaluate(()=>document.fonts.ready.then(()=>true))
    await p.waitForTimeout(750)
    await grid.evaluate(n=>n.scrollIntoView({block:'center',behavior:'instant'}))
    const inspect=()=>grid.evaluate(t=>{
      const last=t.querySelector('tr th:last-child')
      let area=t
      while(area&&!area.matches('.vp-doc')&&(!['auto','scroll'].includes(getComputedStyle(area).overflowX)||area.scrollWidth===area.clientWidth))area=area.parentElement
      const box=area.getBoundingClientRect()
      const all=[last,...t.querySelectorAll('tbody td:last-child')]
      return {fullWidth:area.scrollWidth,seen:area.clientWidth,left:area.scrollLeft,
        overflow:document.documentElement.scrollWidth-innerWidth,dark:document.documentElement.classList.contains('dark'),
        scrollable:getComputedStyle(area).overflowX,coarse:matchMedia('(pointer:coarse)').matches,
        last:all.map(n=>{const r=n.getBoundingClientRect()
          return {text:n.textContent.trim(),visible:r.left>=box.left-1&&r.right<=box.right+1&&
            n.contains(document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2))}
        })}
    })
    await p.waitForTimeout(210)
    const first=await inspect()
    const r=await grid.boundingBox()
    await p.mouse.move(r.x+r.width/2,r.y+r.height/2)
    await p.mouse.wheel(410,0)
    await p.waitForTimeout(420)
    const end=await inspect(),shot=mode+'-right-edge.png'
    await p.screenshot({path:work+'/'+shot})
    const details=p.locator('main #keep-winner ~ details').first()
    const button=details.locator('summary')
    await button.tap()
    const answer=(await details.innerText()).includes('0.001802')&&await details.evaluate(n=>n.open)
    await button.tap()
    const closed=await details.evaluate(n=>!n.open)
    return {first,end,shot,answer,closed,errors}
  }finally{await ctx.close()}
}
