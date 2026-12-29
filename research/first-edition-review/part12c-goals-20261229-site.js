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
          const board=main.locator('.bounds-lab')
          const menu=board.locator('select')
          const figure=main.locator('img[src*="roofline-hypothetical.svg"]')
          await figure.scrollIntoViewIfNeeded()
          await figure.evaluate(img=>img.decode())
          check(await figure.evaluate(img=>img.naturalWidth>400&&img.alt.includes('假想Roofline')),id)
          check(await main.locator('#stage-bounds').count()===1,id)
          const answer=main.locator('details summary').filter({hasText:'对照四次读取'})
          await press(answer)
          check(await answer.evaluate(s=>s.parentElement.open),id)
          await press(answer)
          record('figure',true)
          for(const [peak,bandwidth,...expected] of cases.variants){
            await menu.first().selectOption(String(peak))
            await menu.last().selectOption(String(bandwidth))
            const view=await board.evaluate(el=>({
              values:[...el.querySelectorAll('.term b,.result b')].map(b=>parseFloat(b.textContent)*1000),
              fits:el.scrollWidth<=el.clientWidth+1,
              widths:[...el.querySelectorAll('.term i i')].map(b=>b.getBoundingClientRect().width/b.parentElement.getBoundingClientRect().width)
            }))
            const max=Math.max(...expected.slice(0,4))
            check(view.fits&&view.widths.length===4&&view.widths.every((x,i)=>Math.abs(x-expected[i]/max)<0.001),[width,px,peak,bandwidth,view])
            check(view.values.length===7&&view.values.every((v,i)=>Math.abs(v-expected[i])<1e-7),[view.values,expected])
            record(peak,bandwidth,...view.values.slice(-3).map(x=>Math.round(x*10)/10))
            if(px===17&&peak===2&&bandwidth===100 || px===22&&peak===8&&bandwidth===25)await capture(board,'bounds'+px)
          }
          await press(board.locator('button'))
          check(await menu.first().inputValue()==='2'&&await menu.last().inputValue()==='100',id)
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
