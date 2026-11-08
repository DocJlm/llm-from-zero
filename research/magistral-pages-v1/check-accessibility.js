async page => {
  const base = 'http://127.0.0.1:4263/llm-from-zero/zh-cn/'
  const contrast = [], scrollRegions = []
  for (const slug of ['models/magistral','papers/magistral','labs/operation-order']) {
    await page.setViewportSize({width:390,height:844})
    await page.goto(base+slug)
    await page.locator('.reading-toolbar').waitFor()
    for (const dark of [false,true]) {
      await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark)
      await page.waitForTimeout(650)
      const values = await page.locator('.magistral-lab :is(legend,label,caption,output,dd),.vp-doc h1').evaluateAll(nodes => {
        function rgb(s) {return s.match(/[\d.]+/g).map(Number)}
        function over(top, bottom) {
          const opacity = top[3] ?? 1
          return top.slice(0,3).map((c,i)=>c*opacity+bottom[i]*(1-opacity))
        }
        function luminance(color) {
          const lin = color.slice(0,3).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4)
          return .2126*lin[0]+.7152*lin[1]+.0722*lin[2]
        }
        return nodes.map(el=>{
          const ancestors=[]
          for(let a=el;a;a=a.parentElement) ancestors.push(a)
          let background=[255,255,255]
          for(const a of ancestors.reverse()) background=over(rgb(getComputedStyle(a).backgroundColor),background)
          const fore=luminance(over(rgb(getComputedStyle(el).color),background)),back=luminance(background)
          return {element:el.tagName,ratio:(Math.max(fore,back)+.05)/(Math.min(fore,back)+.05)}
        })
      })
      if(values.some(v=>!Number.isFinite(v.ratio)||v.ratio<4.5))throw Error(JSON.stringify({slug,dark,values}))
      contrast.push({slug,dark,values})
    }
    for (const selector of ['[data-numeric-scroll]','.katex-display']) {
      for (const region of await page.locator(selector).all()) {
        const info = await region.evaluate(el=>({width:el.clientWidth,scroll:el.scrollWidth,tabIndex:el.tabIndex}))
        if(info.scroll<=info.width+1) continue
        await region.focus()
        await region.press('ArrowRight')
        await page.waitForTimeout(300)
        const left=await region.evaluate(el=>el.scrollLeft)
        if(info.tabIndex<0||left<=0)throw Error(JSON.stringify({slug,selector,info,left}))
        scrollRegions.push({slug,selector,...info,scrolled:left})
      }
    }
  }
  return {contrast,scrollRegions}
}
