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
          const board=main.locator('.resident-kv')
          const clock=main.locator('.batch-clock')
          const chart=main.locator('.teaching-diagram .diagram-scroll')
          await chart.locator('svg').waitFor({state:'visible',timeout:20000})
          check(await chart.locator('g.node').count()===7,id)
          check(await main.locator('#resident-kv').count()===1,id)
          const gib=x=>(x/2**30).toFixed(3)+' GiB'
          for(const [c,t,cache,total,left] of cases.variants){
            await board.locator('select').first().selectOption(String(c))
            await board.locator('select').last().selectOption(String(t))
            const data=await board.evaluate(e=>({
              fits:e.scrollWidth<=e.clientWidth+1,
              numbers:Array.from(e.querySelectorAll('.kv b'),el=>el.textContent),
              what:e.querySelector('.remaining span').textContent,
              size:Array.from(e.querySelectorAll('.meter i'),el=>el.getBoundingClientRect().width/e.querySelector('.meter').getBoundingClientRect().width)
            }))
            check(data.fits&&data.numbers.join()===[20e9,cache,total,Math.abs(left)].map(gib).join(),[c,t,width,px,data])
            check(data.what===(left<0?'已超出':'尚余')&&data.size.every((x,i)=>Math.abs(x-[20e9,cache][i]/(25*2**30))<.001),data)
            record(c,t,data.numbers[2],data.what)
            if(px===17&&c===8&&t===2048||px===22&&c===32&&t===4096)await capture(board,'kv'+px)
          }
          const groups=clock.locator('.switches [role=group]')
          for(const [overlap,refresh,seconds,total,gpu,gap,rows] of cases.scores){
            const chosen=[+overlap,refresh-1,[12,20,28].indexOf(seconds)]
            for(let i=0;i<3;i++){
              const key=groups.nth(i).locator('button').nth(chosen[i])
              if(await key.getAttribute('aria-pressed')!=='true')await press(key)
            }
            const view=await clock.evaluate(e=>({
              fits:e.scrollWidth<=e.clientWidth+1,
              summary:Array.from(e.querySelectorAll('.metrics strong'),n=>parseInt(n.textContent)),
              rows:Array.from(e.querySelectorAll('.batch'),b=>[
                b.querySelector('.readout').innerText.match(/[0-9]+/g).map(Number).slice(1),
                b.querySelector('.timing').innerText.match(/[0-9]+/g).map(Number)
              ])
            }))
            check(view.fits&&view.summary.join()===[total,gpu,gap].join(),[width,px,chosen,view])
            for(let i=0;i<5;i++){
              const [start,ready,train,end,sampled,current,g]=rows[i]
              const [a,b]=view.rows[i]
              check(a.join()===[sampled,current,g].join()&&b.join()===[start,ready,...(train>ready?[train-ready]:[]),train,end].join(),[chosen,i,a,b,rows[i]])
            }
            record('timing',overlap,refresh,seconds,...view.summary)
            if(overlap&&refresh===1&&seconds===(px===17?12:28))await capture(clock,'clock'+px)
          }
          await press(clock.locator('.foot button'))
          check((await clock.locator('.metrics strong').first().textContent()).startsWith('112'),id)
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
