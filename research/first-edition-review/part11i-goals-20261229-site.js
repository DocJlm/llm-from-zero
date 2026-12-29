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
          const board=main.locator('.reasoning-stages')
          check(await main.locator('#stage-comparison').count()===1,id)
          const figures=main.locator('.teaching-diagram')
          check(await figures.count()===2,id)
          for(let i=0;i<2;i++){
            const fig=figures.nth(i)
            const graph=fig.locator('.diagram-scroll')
            const svg=graph.locator('svg')
            await svg.waitFor({state:'visible',timeout:20000})
            const visible=await graph.evaluate(el=>{
              const labels=[...el.querySelectorAll('g.node')].map(n=>n.textContent)
              const before=el.scrollLeft
              el.scrollLeft=el.scrollWidth
              const works=el.scrollWidth<=el.clientWidth+1||el.scrollLeft>0
              el.scrollLeft=before
              return [labels.length,works,el.querySelector('svg').getBoundingClientRect().height>80]
            })
            check(visible[0]===(i===0?11:8)&&visible[1]&&visible[2],[i,visible])
            const summary=fig.locator('summary')
            await press(summary)
            check(await fig.locator('pre').isVisible(),id)
            await press(summary)
            check(!(await fig.locator('pre').isVisible()),id)
            record('diagram',i,...visible)
          }
          const choices=board.locator('select')
          for(const [a,b,fromA,fromB,...delta] of cases.variants){
            await choices.first().selectOption({label:a})
            await choices.last().selectOption({label:b})
            const data=await board.evaluate(e=>({
              changes:Array.from(e.querySelectorAll('.metric b'),b=>Math.round(Number(b.textContent)*10)),
              origins:Array.from(e.querySelectorAll('.origins b'),b=>b.textContent),
              fits:e.scrollWidth<=e.clientWidth+1,
              text:e.querySelector('.relation').textContent
            }))
            check(data.fits&&data.changes.join()===delta.join()&&data.origins.join()===[fromA,fromB].join(),[a,b,data])
            if(a==='Dev2'&&b==='Dev3')check(data.text.includes('筛好的回答'),data)
            record(a,b,...data.changes)
            if(a==='Dev2'&&b===(px===17?'Dev3':'Dev1')){
              await capture(board,'stages'+px)
              await press(board.locator('button'))
              check(await choices.first().inputValue()===b && await choices.last().inputValue()===a,id)
              check(await board.locator('.relation').textContent()===data.text,id)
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
