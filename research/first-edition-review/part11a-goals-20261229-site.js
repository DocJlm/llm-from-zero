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
          check(await main.locator('#four-draws').count()===1,id)
          const box=main.locator('.score-batch')
          const buttons=box.getByRole('button')
          const num=x=>{const [a,b=1]=x.split('/');return Number(a)/Number(b)}
          let current=await buttons.locator('b').allTextContents()
          check(current.length===4,current)
          for(const row of cases.variants){
            for(let i=0;i<4;i++){
              if(current[i]!==row.actions[i])await press(buttons.nth(i))
            }
            current=await buttons.locator('b').allTextContents()
            check(current.join('')===row.actions,current)
            const got=await box.evaluate(el=>{
              const text=key=>el.querySelector(key).textContent
              return [text('.probability'),text('.mean'),text('.next'),text('.decision strong'),
                ...Array.from(el.querySelectorAll('button'),b=>[b.getAttribute('aria-pressed'),
                  b.querySelector('span').textContent,b.getBoundingClientRect().height>=44]),
                el.scrollWidth-el.clientWidth<=1 && document.documentElement.scrollWidth-innerWidth<=1]
            })
            const want=[num(row.probability)*256+'/256',num(row.meanDirection).toFixed(3),
              (row.nextA*100).toFixed(2)+'%',row.nextA>.25?'高':'低',
              ...current.map(a=>[String(a==='A'),a==='A'?'+2.25':'-0.25',true]),true]
            check(JSON.stringify(got)===JSON.stringify(want),[row.actions,got,want])
            record(row.actions,...got.slice(0,4))
            if(px===22&&row.actions==='ABBB'||px===17&&row.actions==='BBBB')await capture(box,row.actions)
          }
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
