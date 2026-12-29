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
          const prior=main.locator('.paper-weights')
          const slider=prior.locator('#question-share')
          const toggle=prior.locator('input[type=checkbox]')
          for(const [k,row] of Object.entries(cases.scores)){
            const [tick,missing]=k.split('-').map(Number)
            if(await toggle.isChecked()!==Boolean(missing)){
              if(touch)await press(prior.locator('label.toggle'))
              else await toggle.press('Space')
            }
            check(await toggle.isChecked()===Boolean(missing),[k,width,px,'checked'])
            if([20,24,30].includes(tick))await press(prior.locator('button').nth([20,24,30].indexOf(tick)))
            else if(!tick||tick===60)await slider.press(tick===60?'End':'Home')
            else await slider.evaluate((input,value)=>{input.value=value;input.dispatchEvent(new Event('input',{bubbles:true}))},String(tick))
            const got=await prior.evaluate(el=>Array.from(el.querySelectorAll('.control strong,#other-shares b,.paper strong,.result b'),item=>item.innerText))
            check(JSON.stringify(got)===JSON.stringify(row),[k,got,row])
            check(await slider.getAttribute('aria-valuetext')===row[0],[k,row[0]])
            record('score',k,got)
            if(k==='36-1')await capture(prior,'weights'+px)
          }
          const box=main.locator('.paper-review')
          for(const [k,r] of Object.entries(cases.variants)){
            const [q,e]=k.split('-').map(Number)
            if(!e)await press(box.locator('.complete button').nth(q))
            await press(box.locator('.partial button').nth(e))
            const got=await box.evaluate(el=>Array.from(el.querySelectorAll('[aria-pressed=true],.kv b'),v=>v.innerText))
            const expected=[['原判通过','改判未过','暂不判'][q],['原判未过','暂不判'][e],'11 / 12',r.pending.join('、')||'无',r.low+' / '+r.graded,r.eligible.join('、'),
              r.low+' / 12'+(r.high!==r.low?' 至 '+r.high+' / 12':'')]
            check(JSON.stringify(got)===JSON.stringify(expected),[k,got,expected])
            check(await box.evaluate(el=>Array.from(el.querySelectorAll('button,.kv,.result,.quiet')).every(v=>v.scrollWidth<=v.clientWidth+1)),[width,px,k])
            record(k,got)
            if(k===(px===17?'0-1':'2-1'))await capture(box,'grade'+px)
          }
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
