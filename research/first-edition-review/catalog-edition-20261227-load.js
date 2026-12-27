async page=>{
  const base=__BASE__
  const reports=[],errors=[]
  for(const width of [320,1280]){
    const context=await page.context().browser().newContext({viewport:{width,height:900},
        reducedMotion:'reduce',hasTouch:width===320,isMobile:width===320})
    try{
      const p=await context.newPage()
      const need=(test,extra)=>{if(!test)throw Error(JSON.stringify(extra))}
      p.setDefaultTimeout(45000)
      await p.addInitScript(()=>performance.setResourceTimingBufferSize(5000))
      p.on('pageerror',e=>errors.push(e.message.slice(0,150)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,150))})
      p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
      p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('outside')})
      const start=base+'zh-cn/papers/'
      const target=base+'zh-cn/models/mimo-7b#four-headers'
      const phase=async()=>p.evaluate(()=>{
        const all=[...performance.getEntriesByType('navigation'),...performance.getEntriesByType('resource')]
          .filter(r=>/^https?:/.test(r.name))
        const count=rows=>({items:rows.length,decoded:rows.reduce((s,r)=>s+r.decodedBodySize,0),
          encoded:rows.reduce((s,r)=>s+r.encodedBodySize,0)})
        const scripts=all.filter(r=>r.name.endsWith('.js'))
        const index=scripts.filter(r=>r.name.includes('@localSearchIndexroot.'))
        const parts=all.filter(r=>r.name.includes('/assets/search/')&&r.name.endsWith('.json'))
        return {all:count(all),js:count(scripts),index:count(index),parts:count(parts),
          big:scripts.filter(r=>r.decodedBodySize>=500000).map(r=>[r.name.split('/').pop(),r.decodedBodySize]),
          overflow:document.documentElement.scrollWidth-innerWidth}
      })
      const response=await p.goto(start,{waitUntil:'networkidle'})
      need(response.ok(),response.status())
      await p.locator('main #filter-paper').waitFor()
      await p.evaluate(()=>document.fonts.ready)
      const landing=await phase()
      const filter=p.locator('main #filter-paper')
      await filter.fill('weizenbaum.eliza.1966.pdf')
      await p.waitForFunction(()=>document.querySelector('.content-directory [role=status]').textContent.trim()==='1 篇')
      need(await p.locator('.content-directory a[href*="/papers/eliza"]').count()===1,'local filter')
      await p.waitForLoadState('networkidle')
      const filtered=await phase()
      const search=p.getByRole('button',{name:'搜索教程',exact:true})
      if(width===320)await search.tap()
      else await search.click()
      const panel=p.locator('.VPLocalSearchBox')
      const box=panel.locator('input[type=search]')
      await box.waitFor()
      await p.waitForLoadState('networkidle')
      const opened=await phase()
      await box.fill('文件头 格子数')
      await p.waitForFunction(href=>document.querySelector('.VPLocalSearchBox a.result')?.href===href,target)
      const queried=await phase()
      await panel.locator('a.result').first().click()
      await p.waitForURL(target)
      await p.waitForFunction(()=>{const top=document.getElementById('four-headers')?.getBoundingClientRect().top
        return top>5&&top<innerHeight-20})
      await p.waitForLoadState('networkidle')
      const arrived=await phase()
      need(landing.overflow<=1&&arrived.overflow<=1,{width,landing,arrived})
      reports.push({width,landing,filtered,opened,queried,arrived})
    }finally{await context.close()}
  }
  return {errors,reports}
}
