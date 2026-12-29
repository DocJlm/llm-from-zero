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
          const board=main.locator('.rollout-budget')
          check(await main.locator('#resume-rollout-budget').count()===1,id)
          const slider=board.locator('input[type=range]')
          const jumps=board.locator('button')
          await slider.press('Home')
          for(const [step,finished,pending,cursor,left,fresh] of cases.variants){
            const index=[8,9,10,23].indexOf(step)
            if(index>=0)await press(jumps.nth(index))
            else if(step)await slider.press('ArrowRight')
            const view=await board.evaluate(e=>({
              boxes:[...e.querySelectorAll('.numbers b')].map(x=>parseInt(x.textContent,10)),
              colored:e.querySelectorAll('i.done').length,
              partial:e.querySelectorAll('.partial').length,
              note:e.querySelector('.next').textContent,
              actual:e.querySelector('.next strong').textContent,
              fits:e.scrollWidth<=e.clientWidth+1,
              over:Array.from(e.querySelectorAll('*')).filter(t=>t.getBoundingClientRect().right>e.getBoundingClientRect().right+1).slice(0,3).map(t=>[t.tagName,t.className,t.offsetWidth,t.offsetLeft,getComputedStyle(t).margin])
            }))
            check(view.fits&&view.colored===step&&view.partial===Number(!!pending),[width,px,step,view])
            check(view.boxes.join() === [finished,cursor,left,fresh].join(),[step,view])
            check(view.actual===(step===9?'实际恢复点':'按规则推算'),view)
            const action=pending?'沿用第 '+pending+' 批':left?'新采第 '+(finished+1)+' 批':'12 批都完成了'
            check(view.note.includes(action),[view,action])
            record('position',step,view.partial,...view.boxes)
            if(step===(px===17?9:23))await capture(board,'step'+step)
          }
          await press(jumps.nth(1))
          check(await slider.inputValue()==='9',id)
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
