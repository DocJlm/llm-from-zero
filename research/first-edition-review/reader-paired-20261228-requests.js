async page => {
  const {base}=__CONFIG__
  const errors=[],runs=[]
  const check=(ok,why)=>{if(!ok)throw Error(JSON.stringify(why))}
  for (const width of [320,1280]) {
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:980},hasTouch:width===320,locale:'zh-CN',reducedMotion:'reduce'
    })
    try {
      const p=await ctx.newPage()
      const requests=[],stages=[]
      let from=0
      p.setDefaultTimeout(22000)
      p.on('pageerror',error=>errors.push(error.message.slice(0,160)))
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(0,125)])})
      p.on('request',r=>{
        if(!/^https?:/.test(r.url()))return
        if(!r.url().startsWith(base)||r.method()!=='GET')errors.push([r.method(),r.url().slice(0,125)])
        else requests.push(decodeURIComponent(r.url().slice(base.length).split('?')[0]))
      })
      async function settled(action) {
        await p.waitForTimeout(650)
        await p.waitForLoadState('networkidle')
        const tail=requests.slice(from)
        from=requests.length
        stages.push({action,total:tail.length,files:tail.filter(x=>x.startsWith('assets/')&&/\.(js|json)$/.test(x))})
      }
      const story=base+'zh-cn/course/15-applications/retrieval-answer-evaluation'
      const res=await p.goto(story,{waitUntil:'networkidle'})
      check(res.ok(),story)
      await p.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
      await settled('article')
      const open=async()=>{
        await p.getByRole('button',{name:'搜索教程',exact:true}).click()
        await p.locator('.VPLocalSearchBox input[type=search]').waitFor()
      }
      const search=async(text,prefix)=>{
        await p.locator('.VPLocalSearchBox input[type=search]').fill(text)
        const link=p.locator('.VPLocalSearchBox a.result').first()
        await link.waitFor()
        await p.waitForFunction(h=>document.querySelector('.VPLocalSearchBox a.result')?.href.startsWith(h),prefix)
        return link
      }
      await open()
      await settled('open')
      const jump=await search('两张表差 10 题',story+'#paired-hits')
      await settled('query')
      await jump.click()
      await p.waitForURL(story+'#paired-hits')
      await p.locator('main .paired-hits').waitFor()
      await settled('jump')
      await open()
      await search('两张表差 10 题',story+'#paired-hits')
      await settled('repeat')
      const route=base+'zh-cn/course/16-multimodal/image-diffusion'
      const topic=await search('从噪声到图片，扩散在学什么',route)
      await settled('other')
      await topic.click()
      await p.waitForURL(route+'*')
      await p.locator('main h1').filter({hasText:'从噪声到图片'}).waitFor()
      await settled('chapter')
      check(requests.some(k=>k.startsWith('assets/chunks/@localSearchIndexroot.')),requests.length)
      check(requests.some(k=>k.startsWith('assets/search/')),'expected search fragments')
      runs.push({width,stages})
    } finally {await ctx.close()}
  }
  return {errors,runs}
}
