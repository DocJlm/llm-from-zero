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
      const hit=(box,name)=>press(box.getByRole('button',{name,exact:true}))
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
          const toggle=async el=>{
            await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
            if(touch)await el.tap()
            else await el.press('Space')
          }
          const question=main.locator('details summary').first()
          await press(question)
          check(await question.evaluate(e=>e.parentElement.open)===(px===17),id)
          record('exercise',px===17)
          if(id===702){
            const graph=main.locator('img[src*="first-lm-loss"]')
            await graph.scrollIntoViewIfNeeded()
            await graph.evaluate(img=>img.decode())
            check(await graph.evaluate(img=>img.naturalWidth>0&&img.alt.includes('60')),id)
            const box=main.locator('.eval-steps')
            for(const c of cases.choices){
              await hit(box.locator('.interval'),c.interval+' 步')
              const steps=box.locator('.steps')
              check((await steps.locator('button').allInnerTexts()).join()===c.steps.join(),c)
              check(await steps.locator('[aria-pressed=true]').innerText()===String(c.winner),c)
              check(await box.getByRole('status').locator('b').innerText()===String(c.winner),c)
              for(const step of c.steps){
                await hit(steps,String(step))
                const point=cases.points.find(p=>p.step===step)
                const values=await box.locator('dd').allInnerTexts()
                check(values.join()===[point.training.toFixed(6),point.validation.toFixed(6)].join(),values)
                check(await steps.locator('[aria-pressed=true]').innerText()===String(step),c)
                const label=await box.getByRole('status').innerText()
                check(label.includes('第 '+step+' 步')&&label.includes(step===c.winner?'胜出':'比最低值高'),label)
                check(await box.evaluate(e=>e.scrollWidth<=e.clientWidth+1),c)
                record(c.interval,step)
                if(px===(touch?22:17)&&((c.interval===20&&step===200)||(c.interval===40&&step===80)))await capture(box,c.interval)
              }
            }
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('6.4 MB'),[url,label])
          const result=await p.evaluate(async path=>{
            const res=await fetch(path,{cache:'no-store'})
            if(!res.ok)throw Error(path)
            const blob=await res.arrayBuffer()
            const hash=await crypto.subtle.digest('SHA-256',blob)
            return [blob.byteLength,Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')]
          },url)
          check(result[1]===cases.package,result)
          links.push([width,id,url.slice(base.length),...result])
        }
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
