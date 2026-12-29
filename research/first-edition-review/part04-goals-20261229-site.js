async page=>{
  const {base,slugs,cases,folder}=__CONFIG__
  const visits=[],errors=[],states=[],links=[],images=[]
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
        for(const img of await main.locator('img[src*="/images/neural-networks/"]').all()){
          const src=await img.evaluate(async el=>{el.loading='eager';await el.decode();return el.currentSrc})
          check(src.startsWith(base),src)
          images.push([width,src.slice(base.length)])
        }
        for(const px of [17,22]){
          await p.emulateMedia({colorScheme:px===22?'dark':'light'})
          await p.waitForFunction(n=>document.documentElement.classList.contains('dark')===(n===22),px)
          await p.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),px)
          const capture=async box=>{
            const original=p.viewportSize()
            const height=Math.ceil((await box.boundingBox()).height)+300
            if(height>original.height)await p.setViewportSize({width,height})
            await box.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
            await box.screenshot({path:folder+'/'+id+'-'+width+'.png',animations:'disabled'})
            if(height>original.height)await p.setViewportSize(original)
          }
          if(id===401){
            const box=main.locator('.xor-weights')
            for(const d of [false,true]){
              await hit(box,d?'第二列翻倍':'原始权重')
              for(const t of [false,true]){
                await hit(box,t?'转置后再乘':'按原方向乘')
                const cards=box.locator('.cases button')
                const values=(await cards.locator('strong').allTextContents()).map(Number)
                const failed=d&&t
                check(values.join()===[-1,1,1,failed?0:-1].join(),values)
                for(let i=0;i<4;i++){
                  const card=cards.nth(i)
                  await press(card)
                  const trace=await box.getByRole('status').innerText()
                  const wrong=failed&&i===3
                  check(await card.getAttribute('aria-pressed')==='true' && trace.includes('= '+values[i])
                    &&trace.includes(wrong?'多报了一次':'这条判对了'),[i,d,t,trace])
                  states.push([width,px,id,d,t,i,values[i],wrong])
                }
                if(failed&&px===(touch?22:17))await capture(box)
              }
            }
          }
          if(id===411){
            const box=main.locator('.topic-run')
            const slider=box.getByRole('slider')
            for(const step of [10,11,13,17,48]){
              await slider.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
              await slider.press(step===48?'End':'Home')
              if(step!==48)for(let i=1;i<step;i++)await slider.press('ArrowRight')
              check(await slider.inputValue()===String(step),step)
              const c=cases[step-1]
              for(const delayed of [false,true]){
                await hit(box,delayed?'只留引用':'入选时复制')
                const tags=await box.locator('.readout strong').allTextContents()
                const chosen=delayed?step:c.selected
                const changed=delayed?c.changed:0
                const body=await box.locator('.readout').innerText()
                check(tags.join('|')==='第 '+chosen+' 步|'+changed+' / 59',tags)
                if(chosen===13)check(body.includes('答对 2 / 3'),body)
                if(chosen===11)check(body.includes('0.4957'),body)
                if(chosen===17)check(body.includes('0.1232'),body)
                if(step===17)check((await box.locator('dd').last().innerText()).includes('t9、t7、t5'),step)
                if(step===17&&delayed&&px===(touch?22:17))await capture(box)
                states.push([width,px,id,step,delayed,chosen,changed])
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
          const response=await ctx.request.get(url)
          check(response.ok(),url)
          links.push([width,id,url.slice(base.length),(await response.body()).length])
        }
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states,images}
}
