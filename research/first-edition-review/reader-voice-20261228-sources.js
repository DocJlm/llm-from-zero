async page => {
  const {base,probes}=__CONFIG__
  const ctx=await page.context().browser().newContext({hasTouch:true,locale:'zh-CN',reducedMotion:'reduce'})
  const errors=[],cases=[]
  const check=(ok,...detail)=>{if(!ok)throw Error(JSON.stringify(detail).slice(0,700))}
  try {
    const p=await ctx.newPage()
    p.setDefaultTimeout(25000)
    p.on('pageerror',err=>errors.push(err.message.slice(0,150)))
    p.on('response',res=>{if(res.status()>=400)errors.push([res.status(),res.url().slice(0,120)])})
    await p.route('**/*',r=>{
      const req=r.request()
      if(req.method()!=='GET'||!req.url().startsWith(base)){
        errors.push([req.method(),req.url().slice(0,120)])
        return r.abort()
      }
      return r.continue()
    })
    for(const width of [320,1280]){
      await p.setViewportSize({width,height:1050})
      for(const {slug,sources} of probes){
        const result=await p.goto(base+'zh-cn/'+slug,{waitUntil:'domcontentloaded'})
        check(result.ok(),slug)
        await p.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
        const root=p.locator('details.source-list')
        const toggle=root.locator('summary')
        await toggle.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        const press=async el=>width===320?el.tap():el.press('Enter')
        await press(toggle)
        const visible=async()=>root.locator('li a').evaluateAll(links=>links.map(a=>a.getAttribute('href')))
        const expect=async linkList=>{
          const found=await visible()
          check(found.length===linkList.length && found.every((h,i)=>h===linkList[i].url),slug,width,found.length,linkList.length)
          return found.length
        }
        check(await root.evaluate(el=>el.open),slug,'open')
        const counts=[]
        await expect(sources)
        if(sources.length>8){
          const input=root.getByRole('searchbox')
          const reset=root.getByRole('button',{name:'清除',exact:true})
          check(await reset.isDisabled(),slug,'initial reset')
          const example=sources.at(-1)
          for(const term of [example.title,example.url,example.version,'no-such-reader-source-blank-31415926']){
            await input.fill(term)
            await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>resolve())))
            const rows=sources.filter(s=>[s.title,s.url,s.version].some(t=>t.toLowerCase().includes(term.trim().toLowerCase())))
            counts.push(await expect(rows))
          }
          check((await root.innerText()).includes('没有匹配'),slug,'empty')
          await input.press('Escape')
          await expect(sources)
          await input.fill(example.title)
          await press(reset)
          await expect(sources)
          check((await input.inputValue())==='' && (await input.evaluate(el=>document.activeElement===el)),slug,'focus')
        }else check(await root.getByRole('searchbox').count()===0,slug,'short bibliography')
        const size=await root.evaluate(el=>[el.scrollWidth-el.clientWidth,document.documentElement.scrollWidth-innerWidth])
        check(Math.max(...size)<=1,slug,width,size)
        await press(toggle)
        check(!(await root.evaluate(el=>el.open)),slug,'closed')
        cases.push({width,slug,entries:sources.length,counts,size})
      }
    }
    return {errors,cases}
  }finally{await ctx.close()}
}
