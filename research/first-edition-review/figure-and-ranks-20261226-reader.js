async page=>{
  const {base,out,entries}=__DATA__
  const tested=[],lessons=[],errors=[],math=[],icons=[],rootFallback=[]
  const rootIcon=new URL('/favicon.ico',base).href
  const ok=(value,note)=>{if(!value)throw Error(JSON.stringify(note))}
  for(const [width,size] of [[1280,17],[320,22],[390,17],[960,17]]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:940},reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(50000)
      p.on('console',m=>{
        if(m.location().url===rootIcon&&m.text().includes('404'))rootFallback.push({width,kind:'console',status:404})
        else if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push([m.text().slice(0,180),m.location(),p.url()])
      })
      p.on('pageerror',e=>errors.push(e.message.slice(0,180)))
      p.on('response',r=>{
        if(r.url()===rootIcon&&r.status()===404)rootFallback.push({width,kind:'response',status:404})
        else if(r.status()>=400)errors.push([r.status(),r.url().slice(0,132)])
      })
      const profile=base+'12-training-systems/training-profiling'
      await p.goto(profile,{timeout:90000})
      const panel=p.locator('.training-rates')
      await panel.waitFor()
      const save=p.getByRole('button',{name:'收藏本篇',exact:true})
      await save.click()
      if(size===22){
        const controls=p.getByRole('button',{name:'阅读设置',exact:true})
        await controls.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await controls.click()
      }
      await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',size)
      await p.evaluate(()=>document.fonts.ready.then(()=>true))
      const icon=await p.evaluate(async()=>{
        const tag=document.querySelector('head link[rel="icon"]')
        if(!tag)return null
        const res=await fetch(tag.href)
        const bytes=await res.arrayBuffer()
        const h=await crypto.subtle.digest('SHA-256',bytes)
        return {path:new URL(tag.href).pathname,status:res.status,mime:res.headers.get('Content-Type'),
          sha256:Array.from(new Uint8Array(h),n=>n.toString(16).padStart(2,'0')).join('')}
      })
      icons.push({width,icon})
      const summary=panel.locator('summary')
      await summary.focus()
      await panel.locator('input:checked').evaluate(input=>window.scrollBy({top:input.getBoundingClientRect().top-8,behavior:'instant'}))
      await p.waitForTimeout(250)
      await p.keyboard.press('Shift+Tab')
      await p.waitForTimeout(420)
      const hit=await panel.evaluate(panel=>{
        const input=panel.querySelector('input:checked'), box=input.getBoundingClientRect()
        const x=box.left+box.width/2,y=box.top+box.height/2
        const above=document.elementFromPoint(x,y)
        const label=input.closest('label')
        const r=label.getBoundingClientRect()
        const edge=document.elementFromPoint(r.left+8,r.top+2)
        return {top:box.top,labelTop:r.top,firstRow:label.contains(edge),focused:input===document.activeElement,
          visible:above===input,margin:getComputedStyle(input).scrollMarginBlockStart}
      })
      ok(hit.visible&&hit.focused&&hit.firstRow,hit)
      await p.keyboard.press('ArrowRight')
      ok((await panel.locator('input:checked').inputValue())==='replay','arrows')
      const file='tab-'+width+'.png'
      await p.screenshot({path:out+'/'+file,clip:{x:0,y:0,width,height:282}})
      await p.waitForTimeout(850)
      const progress=await p.locator('.reading-progress .progress-text').innerText()
      ok(parseInt(progress)>0,progress)
      await p.reload()
      await panel.waitFor()
      await p.getByRole('button',{name:'已收藏',exact:true}).waitFor()
      await p.waitForFunction(()=>parseInt(document.querySelector('.reading-progress .progress-text')?.textContent)>0)
      await p.waitForTimeout(720)
      const restored=await p.locator('.reading-progress .progress-text').innerText()
      const y=(await panel.boundingBox()).y
      ok(Math.abs(parseInt(progress)-parseInt(restored))<=2&&y<940&&y>-250,[progress,restored,y])
      tested.push({width,size,file,hit,progress,restored,y})
      if(width!==320&&width!==1280)continue
      for(const entry of entries){
        await p.goto(base+entry.key)
        const article=p.locator('main .vp-doc').first()
        await article.waitFor()
        const target=article.locator('a[href="'+entry.link+'"]').first()
        await target.waitFor({state:'attached'})
        let formulas=0
        if(entry.summary){
          const disclosure=article.locator('details').filter({has:p.locator('summary',{hasText:entry.summary})}).first()
          const title=disclosure.locator('summary')
          await title.press('Enter')
          ok(await disclosure.evaluate(e=>e.open),'open')
          const body=await disclosure.innerText()
          ok(body.includes(entry.text),[entry.key,body.slice(-110)])
          formulas=await disclosure.locator('.katex').count()
          ok(formulas>0&&await disclosure.locator('.katex-error').count()===0,[formulas,entry.key])
          const displays=disclosure.locator('.katex-display')
          const n=await displays.count()
          ok(n===(entry.summary==='图中折点'?1:2),[entry.summary,n])
          for(let i=0;i<n;i++){
            const display=displays.nth(i)
            await display.scrollIntoViewIfNeeded()
            await p.waitForTimeout(240)
            const metrics=await display.evaluate(e=>[e.scrollWidth,e.clientWidth])
            const file='math-'+width+'-'+entry.summary.length+'-'+i+'.png'
            await display.screenshot({path:out+'/'+file,animations:'disabled'})
            math.push({width,file,metrics})
          }
          await title.press('Space')
          ok(!(await disclosure.evaluate(e=>e.open)),'close')
        }
        await target.focus()
        await p.waitForTimeout(190)
        const checked=await target.evaluate(a=>{
          const r=a.getBoundingClientRect()
          return {url:a.href,focus:a===document.activeElement,left:r.left,right:r.right,
                  overflow:document.documentElement.scrollWidth-innerWidth,font:getComputedStyle(document.querySelector('main .vp-doc p')).fontSize}
        })
        ok(checked.focus&&checked.overflow<=1&&checked.url===entry.link&&checked.right<=width+1&&checked.left>=-1,checked)
        lessons.push({width,size,key:entry.key,checked,formulas})
      }
    }finally{await ctx.close()}
  }
  return {tested,lessons,errors,math,icons,rootFallback}
}
