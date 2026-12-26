async page=>{
  const {url,out,phase}=__DATA__
  const screens=[]
  for(const width of [320,390,1280]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:width===320?710:860},
      colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    try {
      const p=await ctx.newPage()
      await p.goto(url)
      await p.locator('#filter-course').waitFor({state:'attached'})
      await p.waitForTimeout(550)
      for(const size of [17,22]){
        if(size===22){
          const settings=p.getByRole('button',{name:'阅读设置',exact:true})
          await settings.click()
          await p.getByRole('slider',{name:/字号/}).press('End')
          await settings.click()
        }
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('.vp-doc p')).fontSize===n+'px',size)
        await p.evaluate(()=>document.fonts.ready.then(()=>window.scrollTo({top:0,behavior:'instant'})))
        await p.waitForTimeout(140)
        const stats=await p.evaluate(()=>{
          const sel=s=>document.querySelector(s)
          const rect=s=>sel(s).getBoundingClientRect()
          return {inputTop:Math.round(rect('#filter-course').top),inputBottom:Math.ceil(rect('#filter-course').bottom),
            first:Math.round(rect('main a.directory-chapter').top),height:innerHeight,overflow:document.documentElement.scrollWidth-innerWidth,
            courses:document.querySelectorAll('main a.directory-chapter').length,
            groups:document.querySelectorAll('main .directory-group').length}
        })
        const file=phase+'-'+width+'-'+size+'.png'
        await p.screenshot({path:out+'/'+file,animations:'disabled'})
        screens.push({width,size,file,...stats})
      }
    }finally{await ctx.close()}
  }
  return {screens}
}
