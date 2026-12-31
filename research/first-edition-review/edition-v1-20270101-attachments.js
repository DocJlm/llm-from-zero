async page => {
  const {base,rows,files,folder}=__CONFIG__
  const checks=[],requests=[],saved=[],errors=[]
  const inspect=links=>links.evaluateAll(nodes=>nodes.map(el=>({
    url:el.href, label:el.nextElementSibling?.title, text:el.textContent.trim()
  })))
  for(const width of [320,1280]){
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:900}, hasTouch:width===320, locale:'zh-CN',
      acceptDownloads:true,reducedMotion:'reduce',serviceWorkers:'block'
    })
    try{
      await ctx.route('**/*',async route=>{
        const url=route.request().url()
        if(url.startsWith(base))return route.continue()
        if(Object.hasOwn(files,url)){
          const item=files[url]
          requests.push([width,url])
          return route.fulfill({path:item.file,contentType:'application/zip',
            headers:{'Content-Disposition':'attachment; filename="'+item.name+'"'}})
        }
        errors.push('unexpected request '+new URL(url).origin)
        return route.abort()
      })
      for(const {slug,links} of rows){
        const p=await ctx.newPage()
        p.on('pageerror',e=>errors.push(e.message.slice(0,148)))
        const reply=await p.goto(base+slug,{waitUntil:'networkidle',timeout:30000})
        if(!reply.ok())throw Error('cannot open '+slug)
        const zip=p.locator('a[href*="/llm-from-zero/releases/download/"]')
        const records=await inspect(zip)
        if(records.length!==links.length)throw Error(slug+' number of links '+records.length+' vs '+links.length)
        for(const [i,record] of records.entries()){
          const expected=links[i]
          if(record.url!==expected.url||record.label!==expected.label||!record.text)
            throw Error(JSON.stringify([slug,i,record,expected]))
          checks.push([width,slug,i,record.url])
          if(expected.run!==width)continue
          const target=zip.nth(i)
          await target.evaluate(el=>{
            for(let parent=el.parentElement;parent;parent=parent.parentElement)
              if(parent.tagName==='DETAILS')parent.open=true
            el.scrollIntoView({block:'center',behavior:'instant'})
          })
          const found=new Promise((resolve,reject)=>{
            const timeout=setTimeout(()=>reject(Error('no file '+record.url)),40000)
            const finish=d=>{clearTimeout(timeout);resolve(d)}
            p.once('download',finish)
            ctx.once('page',child=>child.once('download',finish))
          })
          if(width===320)await target.tap({timeout:10000})
          else await target.press('Enter',{timeout:10000})
          const download=await found
          const item=files[record.url]
          if(download.suggestedFilename()!==item.name||download.url()!==record.url)throw Error('unexpected attachment')
          await download.saveAs(folder+'/'+item.name)
          await download.delete()
          saved.push([width,slug,record.url])
        }
        await p.close()
      }
    }finally{await ctx.close()}
  }
  return {checks,requests,saved,errors}
}
