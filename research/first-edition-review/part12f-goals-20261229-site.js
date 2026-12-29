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
          const box=main.locator('.replay-closure')
          await main.locator('img[src*="recompute-segments.svg"]').evaluate(img=>img.decode())
          const details=main.locator('details summary').filter({hasText:'重现这六种情况'})
          await press(details)
          check(await details.evaluate(el=>el.parentElement.open)===(px===17),'code')
          record('code',px===17)
          for(const [key,run] of Object.entries(cases.variants)){
            const [c,early]=key.split('/').map(Number)
            const controls=box.locator('.tools')
            await press(controls.first().locator('button').nth([2,3,-2].indexOf(c)))
            await press(controls.last().locator('button').nth(early))
            const dom=await box.evaluate(el=>[
              Array.from(el.querySelectorAll('[aria-pressed=true]'),e=>e.innerText),
              Array.from(el.querySelectorAll('.traces strong'),e=>Number(e.innerText)),
              Array.from(el.querySelectorAll('.kv b'),e=>e.innerText),
              Array.from(el.querySelectorAll('.result b'),e=>Number(e.innerText)),
              !!el.querySelector('.traces .quiet')])
            const u=run.events[2][1]
            const expected=[[c===-2?'−2':String(c),early?'开':'关'],run.events.map(v=>v[1]),
              ['2 × ('+u+') = '+2*u,2*u+' × 2 = '+run.gradient],[run.gradient,12,run.independent],Boolean(early)]
            check(JSON.stringify(dom)===JSON.stringify(expected),[key,dom,expected])
            check(await box.evaluate(el=>Array.from(el.querySelectorAll('button,.kv,.result,.traces>div'))
              .every(x=>x.scrollWidth<=x.clientWidth+1)),[width,px,key])
            record(key,dom)
            if(key===(px===17?'-2/0':'3/1'))await capture(box,'closure'+px)
          }
          const overlap=main.locator('details summary').filter({hasText:'为什么合并后也是'})
          await press(overlap)
          check(await overlap.evaluate(el=>el.parentElement.open)===(px===17),'overlap')
          record('overlap',px===17)
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('2.7 MB'),[url,label])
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
