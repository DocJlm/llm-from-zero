async page=>{
  const {base,slugs,cases,folder}=__CONFIG__
  const visits=[],errors=[],states=[],links=[]
  const check=(ok,msg)=>{if(!ok)throw Error(JSON.stringify(msg).slice(0,420))}
  for (const width of [320,1280]){
    const touch=width===320
    const ctx=await page.context().browser().newContext({viewport:{width,height:touch?780:920},
      hasTouch:touch,reducedMotion:'reduce',locale:'zh-CN'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(8000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('response',r=>{if (r.status()>=400)errors.push([r.status(),r.url().slice(base.length)])})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,140))})
      const press=async el=>{
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        if(touch)await el.tap()
        else await el.press('Enter')
      }
      const main=p.locator('main')
      for(const [key,slug] of Object.entries(slugs)){
        const id=Number(key)
        await p.emulateMedia({colorScheme:'light'})
        check((await p.goto(base+slug,{waitUntil:'networkidle'})).ok(),slug)
        await p.evaluate(()=>document.fonts.ready)
        for(const px of [17,22]){
          await p.emulateMedia({colorScheme:px===22?'dark':'light'})
          await p.waitForFunction(n=>document.documentElement.classList.contains('dark')===(n===22),px)
          await p.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),px)
          const capture=async (box,flag)=>{
            const original=p.viewportSize()
            const height=Math.ceil((await box.boundingBox()).height)+300
            if(height>original.height)await p.setViewportSize({width,height})
            await box.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
            await box.screenshot({path:folder+'/'+id+'-'+width+'-'+flag+'.png',animations:'disabled'})
            if(height>original.height)await p.setViewportSize(original)
          }
          const record=(...values)=>states.push([width,px,id,...values])
          const question=main.locator('details summary').last()
          await press(question)
          check(await question.evaluate(e=>e.parentElement.open)===(px===17),id)
          record('exercise',px===17)
          const components=[main.locator('.coefficient-lab'),main.locator('.circuit-lab')]
          for(const [k,row] of Object.entries(cases.variants)){
            const [type,arg,mode]=k.split('/')
            const first=type==='A'
            const box=components[first?0:1]
            const controls=box.locator('.choices')
            const a=controls.nth(0).getByRole('button',{name:String(Number(arg)/100),exact:true})
            const b=controls.nth(1).locator('button').nth(first?1-Number(mode):Number(mode))
            for(const target of [a,b]){
              if(await target.getAttribute('aria-pressed')!=='true')await press(target)
              check(await target.getAttribute('aria-pressed')==='true',k)
            }
            const got=await box.locator('[role=status] b').allInnerTexts()
            const expected=row.map(v=>first?'('+v.join(', ')+')':String(v))
            check(JSON.stringify(got)===JSON.stringify(expected),[k,got,expected])
            check(await box.evaluate(el=>Array.from(el.querySelectorAll('button,.kv,.paths,.source,.sum,.quiet,b')).every(v=>v.scrollWidth<=v.clientWidth+1)),[width,px,k])
            record(k,got)
            if(k===(px===17?'A/60/1':'A/-40/0'))await capture(box,'write'+px)
            if(k===(px===17?'B/75/0':'B/100/2'))await capture(box,'flow'+px)
          }          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        check(await main.locator('a[href*=".zip"]').count()===0,id)
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
