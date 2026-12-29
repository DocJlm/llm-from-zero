async page=>{
  const { base, first, second }=__CONFIG__
  const tests=[],errors=[]
  const expect=(x,item)=>{if(!x)throw new Error(JSON.stringify(item).slice(0,600))}
  for(const width of [320,390,768,1280]){
    const mobile=width<768
    const context=await page.context().browser().newContext({
      hasTouch:mobile,viewport:{width,height:830},locale:'zh-CN', reducedMotion:'reduce'
    })
    try{
      const p=await context.newPage()
      p.setDefaultTimeout(9000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,160)))
      p.on('response',r=>{if(r.status()>=400) errors.push(r.status())})
      p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base)) errors.push('external')})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text())) errors.push(m.text().slice(0,160))})
      const activate=async el=>{
        await el.evaluate(e=>e.scrollIntoView({behavior:'instant',block:'center'}))
        if(mobile) await el.tap()
        else await el.press('Enter')
      }
      expect((await p.goto(base+first,{waitUntil:'networkidle'})).ok(),width)
      for(const [from,to,text,expected,pattern] of [
        [first,second,'乘以 2/3','分母','correction=0'],
        [second,first,'平均值都接近','0.9','100_000']
      ]){
        const anchor='#'+from.split('#')[1]
        const title=p.locator('main '+anchor)
        await title.waitFor()
        const button=p.locator('main summary').filter({hasText:text})
        await activate(button)
        expect(await button.evaluate(el=>el.parentNode.open),from)
        expect((await button.locator('..').innerText()).includes(expected),expected)
        expect(!await p.locator('main .katex-error').count(),from)
        const snippet=p.locator('main pre').filter({hasText:pattern}).last()
        for(const px of [17,22]){
          await p.evaluate(value=>{
            document.documentElement.classList.toggle('dark',value===22)
            document.documentElement.style.setProperty('--ev-doc-font-size',value+'px')
          },px)
          await p.evaluate(()=>document.fonts.ready)
          const scroll=await snippet.evaluate(el=>{
            const needed=el.scrollWidth-el.clientWidth
            el.scrollLeft=el.scrollWidth
            const seen=el.scrollLeft
            el.scrollLeft=0
            return [needed,seen]
          })
          const status=await button.evaluate(s=>[document.documentElement.scrollWidth-innerWidth,
            s.parentNode.scrollWidth-s.parentNode.clientWidth,parseFloat(getComputedStyle(s).fontSize)])
          expect(Math.max(...status.slice(0,2))<=1&&scroll[1]+1>=scroll[0],[width,px,anchor,status,scroll])
          tests.push({width,px,anchor,scroll,status})
        }
        const link=p.locator('main a[href$="#'+to.split('#')[1]+'"]:not(.header-anchor)').first()
        await activate(link)
        await p.waitForURL(base+to)
        await p.locator('main #'+to.split('#')[1]).waitFor()
      }
    }finally{await context.close()}
  }
  return {tests,errors}
}
