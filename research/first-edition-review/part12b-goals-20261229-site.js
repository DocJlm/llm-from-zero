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
          const board=main.locator('.storage-lab')
          const menu=board.locator('select')
          const shortcut=board.locator('.compare button')
          const fields=['parameters','gradients','optimizer_moments','optimizer_step','retained_outputs','buffers','inputs','targets']
          check(await main.locator('#none-or-zero').count()===1,id)
          for (const [i,item] of cases.variants.entries()){
            await menu.selectOption(String(i))
            const textFits=await menu.evaluate(el=>{
              const style=getComputedStyle(el)
              const ctx=document.createElement('canvas').getContext('2d')
              ctx.font=style.fontWeight+' '+style.fontSize+' '+style.fontFamily
              const available=el.clientWidth-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight)-22
              return ctx.measureText(el.selectedOptions[0].textContent).width<=available
            })
            check(textFits,[width,px,i,'option clipped'])
            const view=await board.evaluate(e=>({
              values:Array.from(e.querySelectorAll('dd'),d=>parseInt(d.textContent)),
              union:e.querySelector('.union').textContent.match(/[0-9]+/g).map(Number),
              delta:e.querySelector('.delta').textContent,
              entries:Number(e.querySelector('p strong').textContent),
              fits:e.scrollWidth<=e.clientWidth+1
            }))
            check(view.fits&&view.entries===item.entries&&view.values.join()===fields.map(k=>item.categories[k]??0).join(),[width,px,i,view])
            check(view.union.join()===[item.owned,item.packed,item.owned+item.packed-item.union,item.union].join(),[i,view])
            if(i){
              const dest=i<=5?i+5:i-5
              const big=[1,2,6,7].includes(i)
              check(view.delta.includes(big?'31092':'一样大'),[i,view.delta])
              await press(shortcut)
              check(await menu.inputValue()===String(dest),dest)
              await press(shortcut)
              check(await menu.inputValue()===String(i),i)
            } else check(!await shortcut.count(),id)
            record('storage',i,item.entries,...view.union)
            if(i===(px===17?1:6))await capture(board,'phase'+i)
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
