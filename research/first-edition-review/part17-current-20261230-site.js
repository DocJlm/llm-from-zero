async page=>{
  const {base,pages}=__CONFIG__
  const visits=[],errors=[]
  for(const width of [320,1280]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:880},hasTouch:width===320,reducedMotion:'reduce',locale:'zh-CN'})
    try {
      const p=await ctx.newPage()
      p.on('pageerror',e=>errors.push(String(e.message).slice(0,150)))
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(base.length)])})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,180))})
      for(const [id,slug,widget,count] of pages) {
        const response=await p.goto(base+slug,{waitUntil:'networkidle',timeout:25000})
        if(!response.ok())throw Error(slug)
        const px=width===320?22:17
        await p.evaluate(async px=>{document.documentElement.style.setProperty('--ev-doc-font-size',px+'px');await document.fonts.ready},px)
        const info=await p.locator('main').evaluate(async(main,widget)=>{
          const data=[...main.querySelectorAll('img')].filter(el=>el.src.startsWith(location.origin+'/llm-from-zero/'))
          for(const el of data){el.loading='eager';await el.decode()}
          const select=q=>main.querySelectorAll(q).length
          const present=[...main.querySelectorAll('[class]')].filter(el=>el.getAttribute('class')===widget).length
          return [present,select('a[href*=".zip"]'),select('.katex-error'),document.documentElement.scrollWidth-innerWidth,select('h1'),data.length,select('.katex-html')]
        },widget)
        if(info[0]!==1||info[1]!==count||info[2]!==0||info[3]>1||!info[4])throw Error(JSON.stringify([id,width,info,widget,count,errors.slice(0,2)]))
        visits.push([id,width,px,...info])
      }
    }finally{await ctx.close()}
  }
  return {visits,errors}
}
