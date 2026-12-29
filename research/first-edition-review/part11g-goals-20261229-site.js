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
          const board=main.locator('.verifier-slots')
          check(await main.locator('#four-verifier-slots').count()===1,id)
          for(const [n,score,...counts] of cases.variants){
            const selects=board.locator('select')
            await selects.first().selectOption(String(n))
            await selects.last().selectOption(String(score))
            const query=await board.evaluate(e=>[...e.querySelectorAll('.stat')].map(s=>[
              s.querySelector('b').textContent, s.querySelectorAll('.filled').length, s.querySelectorAll('i').length
            ]))
            check(query.length===4&&query.every(([text,k,t],i)=>text===counts[i]+' / 24'&&k===counts[i]&&t===24),[query,counts])
            check(await board.evaluate(e=>e.scrollWidth<=e.clientWidth+1),[width,px])
            record('draw',n,score,...counts)
            if(n===2 && score===(px===17?3:2))await capture(board,'draw'+px)
          }
          const fractions=main.locator('.fraction-rewards')
          const fields=await fractions.locator('option').evaluateAll(els=>els.map(e=>e.value))
          check(fields.length===7,fields)
          for(const mode of ['parts','lab']){
            await press(fractions.locator('.rules button').nth(+(mode==='lab')))
            for(const key of fields){
              await fractions.locator('select').selectOption(key)
              const read=await fractions.evaluate(e=>Array.from(e.querySelectorAll('.line'),r=>[
                r.querySelector('.read').textContent,...Array.from(r.querySelectorAll('.cell b'),b=>Number(b.textContent.replace('−','-')))
              ]))
              const win=await fractions.locator('.result b').textContent()
              check(read.length===2&&read.every(row=>row.slice(1).every(Number.isFinite)),read)
              check(await fractions.evaluate(e=>e.scrollWidth<=e.clientWidth+1),[width,px])
              record(mode,key,win,...read)
              if(key===(px===17?'4/2':'4/0')&&mode===(px===17?'parts':'lab'))await capture(fractions,'fraction'+px)
            }
          }
          await press(fractions.locator('.tools button'))
          check(await fractions.locator('select').inputValue()==='4/2',id)
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('8.8 MB'),[url,label])
          const result=await p.evaluate(async path=>{
            const res=await fetch(path,{cache:'no-store'})
            if(!res.ok)throw Error(path)
            const blob=await res.arrayBuffer()
            const hash=await crypto.subtle.digest('SHA-256',blob)
            return [blob.byteLength,Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')]
          },url)
          check(result[1]===cases.packages[url.slice(base.length)].sha256,result)
          links.push([width,id,url.slice(base.length),...result])
        }
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
