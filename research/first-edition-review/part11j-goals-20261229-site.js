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
          const board=main.locator('.pilot-budget')
          check(await main.locator('#pilot-budget').count()===1,id)
          const figures=main.locator('.teaching-diagram')
          check(await figures.count()===2,id)
          for(let i=0;i<2;i++){
            const fig=figures.nth(i)
            const graph=fig.locator('.diagram-scroll')
            await graph.locator('svg').waitFor({state:'visible',timeout:20000})
            const ok=await graph.evaluate(el=>{
              el.scrollLeft=el.scrollWidth
              const works=el.scrollWidth<=el.clientWidth+1||el.scrollLeft>0
              el.scrollLeft=0
              return [el.querySelectorAll('g.node').length,works]
            })
            check(ok[0]===[6,7][i]&&ok[1],[i,ok])
            record('diagram',i,...ok)
          }
          const button=board.locator('button')
          for(const total of [6,8]){
            await board.locator('select').selectOption(String(total))
            for(const mode of ['hint','swapped']){
              if((await button.getAttribute('aria-pressed'))!==String(mode==='swapped'))await press(button)
              const both=await board.evaluate(e=>[...e.querySelectorAll('.route')].map(r=>[
                ...Array.from(r.querySelectorAll('b'),(x,i)=>i<3?parseInt(x.textContent):x.textContent),
                r.querySelectorAll('i').length
              ]))
              for(let i=0;i<2;i++){
                const expected=cases.variants.find(x=>x[0]===total&&x[1]===(i?mode:'even')).slice(2)
                check(both[i].join()===[...expected,total].join(),[both[i],expected])
              }
              check(await board.evaluate(e=>e.scrollWidth<=e.clientWidth+1),[width,px])
              record(total,mode,both[0][5],both[1][5])
              if((total===8&&mode==='hint'&&px===17)||(total===6&&mode==='swapped'&&px===22))
                await capture(board,'budget'+total)
            }
          }
          await press(button)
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
