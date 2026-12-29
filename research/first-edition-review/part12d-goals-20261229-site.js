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
          await main.locator('img[src*="profiler-t4-intervals.svg"]').evaluate(img=>img.decode())
          const rates=main.locator('.training-rates')
          for(const [index,key] of ['reference','replay'].entries()){
            const radio=rates.locator('input').nth(index)
            if(touch)await press(rates.locator('.choose label').nth(index))
            else await radio.press('Space')
            check(await radio.isChecked(),key)
            await press(rates.locator('summary'))
            check(await rates.locator('details').evaluate(e=>e.open),key)
            const readings=await rates.evaluate(el=>['T4','T8'].map(t=>[
              el.querySelector('.reading.'+t+' strong').innerText.replace(' ms',''),
              ...Array.from(el.querySelectorAll('.measure.'+t+' span,.samples.'+t+' div span'),x=>x.innerText)
            ]))
            check(JSON.stringify(readings)===JSON.stringify(cases.scores[key]),[key,readings,cases.scores[key]])
            record(key,readings)
            await press(rates.locator('summary'))
          }
          const board=main.locator('.bmm-events')
          for(const [index,shape] of ['T4','T8'].entries()){
            await press(board.locator('.tools button').nth(index))
            const {calls,groups}=cases.variants[shape]
            check(await board.locator('.tools [aria-pressed=true]').innerText()===shape,shape)
            check(await board.locator('.choices button').count()===12,shape)
            for(const row of calls){
              await press(board.getByRole('button',{name:String(row.id),exact:true}))
              const out=await board.evaluate(el=>{
                const val=s=>el.querySelector(s).innerText
                return [Number(val('.choices [aria-pressed=true]')),val('.kv strong'),val('.kv b'),
                  val('.shapes').replace(/\s/g,''),
                  Array.from(el.querySelectorAll('.path div'),d=>[d.querySelector('span').innerText,d.querySelector('code').textContent]),
                  Array.from(el.querySelectorAll('.result b'),b=>Number(b.innerText))]
              })
              const [,total,forward]=groups.find(([pair])=>JSON.stringify(pair)===JSON.stringify([row.left,row.right]))
              const expected=[row.id,'事件 '+row.id+' · '+(row.stage==='forward'?'前向':'反向'),row.us+' μs',
                '左['+row.left+']右['+row.right+']',row.path.map(([i,key],j)=>[(j?'↑ ':'● ')+i,key]),[total,forward,total-forward]]
              check(JSON.stringify(out)===JSON.stringify(expected),[out,expected])
              const overflow=await board.evaluate(el=>Array.from(el.querySelectorAll('button,.path div,.kv,.result,.shapes'))
                .filter(x=>x.scrollWidth>x.clientWidth+1).map(x=>x.textContent))
              check(overflow.length===0,[shape,row.id,width,px,overflow])
              record(shape,...out)
              if(shape==='T8'&&row.id===(px===17?157:739))await capture(board,'event'+px)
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
