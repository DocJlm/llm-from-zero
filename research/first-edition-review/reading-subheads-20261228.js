async page => {
  const {base, cases}=__CONFIG__
  const errors=[],visits=[]
  const check=(ok,info)=>{if(!ok)throw Error(JSON.stringify(info))}
  for(const width of [320,1280]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:925},hasTouch:width===320,
      locale:'zh-CN',reducedMotion:'reduce'})
    try {
      const p=await ctx.newPage()
      p.setDefaultTimeout(10000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,175)))
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().replace(base,'')])})
      for(const [slug,id,level] of cases){
        const url=base+'zh-cn/course/15-applications/'+slug
        await p.goto('about:blank')
        const r=await p.goto(url+'#'+id,{waitUntil:'networkidle'})
        check(r.ok(),[width,id])
        const heading=p.locator('main #'+id)
        await heading.waitFor()
        const expected=await heading.evaluate(e=>e.textContent.replace(/\u200b/g,'').trim())
        check(await heading.evaluate(el=>el.tagName)==='H'+level,id)
        await p.evaluate(()=>document.fonts.ready)
        await p.mouse.wheel(0,2)
        await p.waitForTimeout(350)
        await heading.evaluate(el=>scrollTo({top:scrollY+el.getBoundingClientRect().top-110,behavior:'instant'}))
        await p.waitForTimeout(500)
        const initial=await heading.evaluate(e=>e.getBoundingClientRect().top)
        check(Math.abs(initial-110)<2,initial)
        const debug=await p.evaluate(()=>({url:location.pathname,app:!!document.querySelector('#app')?.__vue_app__,y:scrollY,
          controls:document.querySelectorAll('.reading-progress').length, saved:Object.keys(localStorage).filter(s=>s.startsWith('llm0-'))}))
        check(debug.controls===1,[id,errors,debug])
        const title=await p.locator('.reading-progress').first().getAttribute('title')
        const saved=await p.evaluate(()=>{
          const key='llm0-reading-bookmark:'+location.pathname
          const record=JSON.parse(localStorage.getItem(key))
          return record && {section:record.section,tag:record.position?.tag,anchor:record.position?.heading}
        })
        check(saved&&saved.tag===('H'+level),[saved,id])
        await p.goto('about:blank')
        await p.goto(url,{waitUntil:'networkidle'})
        await p.waitForFunction(([id,y])=>Math.abs(document.getElementById(id)?.getBoundingClientRect().top-y)<4,[id,initial])
        await p.waitForTimeout(500)
        const y=await heading.evaluate(e=>e.getBoundingClientRect().top)
        check(Math.abs(y-initial)<5,[width,id,y])
        const back=await p.evaluate(()=>({y:scrollY,active:document.querySelector('.reading-progress')?.title||'',values:localStorage.length}))
        const resumed=await p.evaluate(()=>JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))?.section)
        check(resumed===saved.section,[id,errors,saved,resumed])
        const returned=back.active
        check(!!returned,[width,id,back])
        visits.push({width,id,level,expected,initial,y,section:saved.section,tag:saved.tag,anchor:saved.anchor,
                     actual:saved.section===expected,button:title.includes(expected),visibleOnReturn:!!returned,back:resumed===expected})
      }
    }finally{await ctx.close()}
  }
  return {visits,errors}
}
