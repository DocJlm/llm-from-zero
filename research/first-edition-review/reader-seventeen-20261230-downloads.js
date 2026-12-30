async page=>{
  const {base,items,folder}=__CONFIG__
  const events=[],errors=[]
  for(const width of [320,1280]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:880},
      hasTouch:width===320,acceptDownloads:true,reducedMotion:'reduce',locale:'zh-CN'})
    try{
      const release=items.find(v=>v.url)
      let handled=0
      await ctx.route('**/*',async route=>{
        const url=route.request().url()
        if(url===release.url){
          handled++
          return route.fulfill({path:release.file,contentType:'application/zip',
              headers:{'Content-Disposition':'attachment; filename="'+release.name+'"'}})
        }
        if(url.startsWith(base))return route.continue()
        errors.push('offsite')
        return route.abort()
      })
      for(const item of items){
        const p=await ctx.newPage()
        p.on('pageerror',e=>errors.push(e.message.slice(0,122)))
        const res=await p.goto(base+item.slug,{waitUntil:'networkidle',timeout:30000})
        if(!res.ok())throw Error(item.slug)
        const link=p.locator('main a[href$="/'+item.name+'"]').first()
        const href=await link.evaluate(el=>el.href)
        if(href!==(item.url||base+item.path))throw Error(href)
        const label=await link.evaluate(el=>el.nextElementSibling?.title)
        if(label!==item.label)throw Error(JSON.stringify([item.path,label,item.label]))
        const found=new Promise((resolve,reject)=>{
          p.once('download',resolve)
          ctx.once('page',child=>child.once('download',resolve))
          setTimeout(()=>reject(Error('missing download '+item.name)),25000)
        })
        await link.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        if(width===320)await link.tap()
        else await link.press('Enter')
        const download=await found
        if(download.suggestedFilename()!==item.name||download.url()!==href)throw Error('download identity')
        await download.saveAs(folder+'/'+width+'-'+item.name)
        await download.delete()
        events.push([width,item.path,item.slug,Boolean(item.url),label])
        await p.close()
      }
      if(handled!==1)throw Error('release requests '+handled)
    }finally{await ctx.close()}
  }
  return {events,errors}
}
