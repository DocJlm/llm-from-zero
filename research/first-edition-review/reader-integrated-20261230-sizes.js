// Observe actual resource entries on cold loads and one in-site navigation.
async page=>{
  const {base,visits}=__CONFIG__
  const results=[],errors=[]
  const check=(ok,msg)=>{if(!ok)throw Error(JSON.stringify(msg).slice(0,440))}
  for(const width of [320,1280]){
    const touch=width===320
    for(const item of visits){
      const ctx=await page.context().browser().newContext({viewport:{width,height:touch?812:900},
        hasTouch:touch,reducedMotion:'reduce',locale:'zh-CN'})
      try{
        const p=await ctx.newPage()
        const scripts=[]
        p.setDefaultTimeout(30000)
        p.on('pageerror',e=>errors.push(e.message.slice(0,120)))
        p.on('response',res=>{
          if(res.status()>=400||!res.url().startsWith(base)) errors.push([res.status(),res.url().slice(0,160)])
          if(res.request().resourceType()==='script') scripts.push(res.url().slice(base.length))
        })
        await p.addInitScript(()=>performance.setResourceTimingBufferSize(4000))
        const target=base+item.slug
        const outcome=await p.goto(target,{waitUntil:'networkidle'})
        check(outcome.ok(),item.slug)
        await p.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
        const main=p.locator('main')
        await main.waitFor()
        const snapshot=await main.ariaSnapshot()
        check(snapshot.length>20,item.slug)
        const read=async()=>await p.evaluate(prefix=>{
          const r=performance.getEntriesByType('navigation')[0]
          const info=e=>[e.name.slice(prefix.length),e.encodedBodySize,e.decodedBodySize]
          const assets=performance.getEntriesByType('resource').filter(e=>e.name.startsWith(prefix))
          return {documents:info(r),scripts:assets.filter(e=>e.name.endsWith('.js')).map(info),
            count:assets.length,overflow:document.documentElement.scrollWidth-innerWidth}
        },base)
        const cold=await read()
        check(cold.overflow<=1&&cold.scripts.some(r=>r[0]===item.lean),[item.slug,cold.overflow,item.lean])
        const record={width,slug:item.slug,cold,observed:scripts.slice()}
        if(item.next){
          const link=main.locator('a[href$="/'+item.next+'"]').first()
          const dest=base+item.next
          await link.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
          if(touch)await link.tap()
          else await link.press('Enter')
          await p.waitForURL(dest,{waitUntil:'networkidle'})
          await main.locator('h1').filter({hasText:item.newTitle}).waitFor()
          await p.waitForLoadState('networkidle')
          const after=await read()
          check(after.documents[0]===cold.documents[0],'expected same document')
          check(after.overflow<=1 && scripts.includes(item.nextJs),[item.slug,item.nextJs,after.overflow])
          record.transition={to:item.next,loaded:scripts.slice(record.observed.length),
            initialFetch:record.observed.includes(item.nextJs),overflow:after.overflow}
        }
        results.push(record)
      }finally{await ctx.close()}
    }
  }
  return {results,errors}
}
