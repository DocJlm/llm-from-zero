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
          const box=main.locator('.judge-order')
          for(const [key,expected] of Object.entries(cases.variants)){
            const [a,b]=key.split('-').map(Number)
            if(!b)await press(box.locator('.choices').first().locator('button').nth(a))
            await press(box.locator('.choices').last().locator('button').nth(b))
            const got=await box.evaluate(el=>Array.from(el.querySelectorAll('button[aria-pressed=true],.kv b'),v=>v.innerText))
            check(JSON.stringify(got)===JSON.stringify(expected),[key,got,expected])
            check(await box.evaluate(el=>Array.from(el.querySelectorAll('button,.kv,.result,.quiet')).every(v=>v.scrollWidth<=v.clientWidth+1)),[width,px,key])
            record(key,got)
            if(key===(px===17?'0-1':'0-4'))await capture(box,'mapping'+px)
          }
          await p.evaluate(()=>{
            const original=URL.createObjectURL
            URL.createObjectURL=function(value){
              URL.createObjectURL=original
              window.exerciseBlob=value
              return original.call(URL,value)
            }
          })
          const [download]=await Promise.all([p.waitForEvent('download'),press(box.locator('.download-plan'))])
          check(download.suggestedFilename()==='judge-plan-v1.json' && await download.failure()===null,'download')
          const got=await p.evaluate(async()=>{
            const bytes=await window.exerciseBlob.arrayBuffer()
            const data=JSON.parse(await window.exerciseBlob.text())
            const hash=await crypto.subtle.digest('SHA-256',bytes)
            delete window.exerciseBlob
            return [bytes.byteLength,Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join(''),data.slots.filter(s=>s.status==='not_run').length]
          })
          await download.delete()
          check(JSON.stringify(got)===JSON.stringify([cases.scores.bytes,cases.scores.sha256,32]),got)
          record('plan',got)
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('97.7 KB'),[url,label])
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
