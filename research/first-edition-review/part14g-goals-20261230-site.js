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
          const box=main.locator('.evidence-coverage')
          const inspect=async k=>{
            const r=cases.variants[k]
            const got=await box.evaluate(el=>[Array.from(el.querySelectorAll('input'),i=>i.checked),
              Array.from(el.querySelectorAll('label b'),b=>b.innerText),Array.from(el.querySelectorAll('.kv b'),b=>b.innerText)])
            const want=[r.flags,r.labels,[(6-r.checked)+' 条',r.insufficient+' 条',r.checked?r.low+' / '+r.checked:'未定义',
              r.checked+' / 6',r.low+' / 6'+(r.checked===6?'':' 至 '+r.high+' / 6')]]
            check(JSON.stringify(got)===JSON.stringify(want),[k,got,want])
            check(await box.evaluate(el=>Array.from(el.querySelectorAll('button,.kv,.result,.quiet,label')).every(v=>v.scrollWidth<=v.clientWidth+1)),[width,px,k])
            return [r.flags.map(Number).join(''),...got[2]]
          }
          await press(box.locator('.options button').first())
          let previous=0
          for(const k of Object.keys(cases.variants)){
            const number=Number(k.slice(1))
            if(number){
              const j=Math.log2(previous^number)
              check(Number.isInteger(j),[previous,number])
              const label=box.locator('label').nth(j)
              if(touch)await press(label)
              else await label.locator('input').press('Space')
            }
            previous=number
            record(k,await inspect(k))
            if(k===(px===17?'c31':'c55'))await capture(box,'claims'+px)
          }
          await press(box.locator('.options button').last())
          record('all',await inspect('c63'))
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
