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
          const question=main.locator('details summary').filter({hasText:'展开解答'}).last()
          await press(question)
          check(await question.evaluate(e=>e.parentElement.open)===(px===17),id)
          record('exercise',px===17)
          if(id===901){
            const box=main.locator('.length-cost')
            const select=box.getByRole('combobox')
            for(const variant of cases.variants){
              await select.selectOption(variant.model)
              for(const [mode,name] of [['tokens','固定总位置数'],['steps','固定步数']]){
                await hit(box,name)
                check(await box.getByRole('button',{name,exact:true}).getAttribute('aria-pressed')==='true',name)
                const shown=await box.evaluate(e=>{
                  const all=selector=>Array.from(e.querySelectorAll(selector))
                  return {
                    runs:all('.run').map(row=>[row.innerText.replaceAll(',',''),...Array.from(row.querySelectorAll('i'),i=>i.getBoundingClientRect().width / i.parentElement.getBoundingClientRect().width)]),
                    parts:all('dd').map(v=>v.innerText.replaceAll(',','')),
                    delta:e.querySelector('.delta').innerText.replaceAll(',',''),
                    overflow:e.scrollWidth-e.clientWidth,
                    min:Math.min(...all('button, select').map(i=>i.getBoundingClientRect().height))
                  }
                })
                const amounts=variant.rows.map((row,i)=>{
                  const steps=(mode==='tokens'&&i===0)?200:100
                  const projection=steps*(row.forward.projection+row.backward.projection)
                  const core=steps*(row.forward.core+row.backward.core)
                  const tokens=2*steps*row.length
                  return {steps,projection,core,tokens,total:projection+core,rough:tokens*6*variant.parameters}
                })
                check(shown.runs.length===2&&shown.overflow<=1&&shown.min>=44,shown)
                for(const [i,run] of amounts.entries()){
                  const [text,p1,p2]=shown.runs[i]
                  check(text.includes('长度 '+variant.rows[i].length+' · '+run.steps+' 步')&&
                    text.includes(run.projection+' + '+run.core)&&text.includes(run.total+' FLOPs')&&
                    text.includes(run.tokens+' 个位置')&&text.includes(run.rough+' FLOPs'),[text,run])
                  check(Math.abs(p1-run.projection/amounts[1].total)<.001&&
                    Math.abs(p2-run.core/amounts[1].total)<.001,[p1,p2,run])
                }
                const parts=[String(variant.parameters),String(variant.matrix),variant.weights+' 字节',
                  variant.rows.map(r=>r.cache).join(' → ')+' 字节',variant.adam+' 字节']
                check(JSON.stringify(shown.parts)===JSON.stringify(parts),shown.parts)
                const gap=amounts[1].total-amounts[0].total
                check(shown.delta.includes(gap+' FLOPs'),shown.delta)
                record(variant.model,mode,gap)
                if(variant.model==='base'&&mode==='tokens'&&px===22) await capture(box,'fixed')
                if(variant.model==='twoKV'&&mode==='steps'&&px===17) await capture(box,'steps')
              }
            }
          }else{
            for(const tag of ['between-two-grid-points','read-both-counts','finite-token-limit']){
              check(await main.locator('#'+tag).count()===1,tag)
            }
            const graph=main.locator('img[src*="images/architecture-scaling/"]').first()
            await graph.scrollIntoViewIfNeeded()
            await graph.evaluate(e=>e.decode())
            check(await graph.evaluate(e=>e.naturalWidth>0&&e.alt.length>8),id)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('504.8 KB'),[url,label])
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
