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
          const box=main.locator('.card-position')
          for(const [k,r] of Object.entries(cases.variants)){
            const [pos,t]=k.split('-').map(Number)
            if(!t)await press(box.locator('.positions button').nth(pos-1))
            await press(box.locator('.modes button').nth(t))
            for(const [i,len] of [104,224,320,r.n].entries()){
              await press(box.locator('.cuts button').nth(i))
              const label=k+'-'+len
              const got=await box.evaluate(el=>[...Array.from(el.querySelectorAll('[aria-pressed=true],.order,.kv b'),v=>v.innerText)])
              const [kept,status,question]=cases.scores[label]
              const expected=[String(pos),r.order.join(' → '),t?'开启':'关闭',i===3?'全部':String(len),r.n+' 个','['+r.start+', '+r.end+')',kept+' / 49',status,question]
              check(JSON.stringify(got)===JSON.stringify(expected),[label,got,expected])
              const geometry=await box.evaluate(el=>{
                const rect=key=>el.querySelector(key).getBoundingClientRect()
                const bar=rect('.track')
                return [bar.width,rect('.retained').width,rect('.card').left-bar.left,rect('.card').width,rect('.cut').left+1-bar.left]
              })
              check([len,r.start,49,len].every((v,j)=>Math.abs(geometry[j+1]-geometry[0]*v/r.n)<.25),[label,geometry])
              record(label,got)
              if(label===(px===17?'3-0-224':'5-1-320'))await capture(box,'card'+px)
            }
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        check(await main.locator('a[href*=".zip"]').count()===0,id)
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
