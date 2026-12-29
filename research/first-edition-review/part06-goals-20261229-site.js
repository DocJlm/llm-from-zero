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
          const toggle=async el=>{
            await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
            if(touch)await el.tap()
            else await el.press('Space')
          }
          if(id===602){
            const box=main.locator('.attention-lab')
            const mode=box.getByLabel('注意力计算方式')
            const query=box.getByLabel('观察查询行')
            const changed=box.getByRole('checkbox')
            for(const c of cases.attention){
              await mode.selectOption(c.mode)
              if(await changed.isChecked()!==c.changed)await toggle(changed)
              for(let i=0;i<3;i++){
                await query.selectOption(String(i))
                const row=await box.locator('.readout code').first().innerText()
                check(row==='['+c.output[i].map(x=>x.toFixed(6)).join(', ')+']',[c.mode,i,row])
                const weights=await box.locator('td.weight b').allInnerTexts()
                check(weights.join()===c.weights[i].map(x=>(100*x).toFixed(3)+'%').join(),[i,weights])
                record(c.mode,c.changed,i)
              }
            }
          }
          if(id===603){
            const box=main.locator('.head-layout')
            for(const c of cases.layouts){
              const button=c.direct?'直接分组':'先拆再换轴'
              await hit(box,button)
              check(await box.getByRole('button',{name:button}).getAttribute('aria-pressed')==='true',button)
              const flag=box.getByRole('checkbox')
              if(await flag.isChecked()!==c.changed)await toggle(flag)
              const found=(await box.locator('.slot b').allInnerTexts()).map(v=>JSON.parse(v))
              check(JSON.stringify(found)===JSON.stringify(c.heads.flat()),[found,c])
              check(await box.locator('.slot.wrong').count()===(c.direct?2:0),c)
              const sentence=await box.getByRole('status').innerText()
              check(sentence.includes((c.changed?90:10)+' 落在'+(c.direct?'头 1 的位置 0':'头 0 的位置 1')),sentence)
              check(await box.evaluate(e=>[e,...e.querySelectorAll('button, .slot, .block')].every(x=>x.scrollWidth<=x.clientWidth+1)),[width,px])
              record(c.direct,c.changed)
              if(px===(touch?22:17)&&c.changed)await capture(box,Number(c.direct))
            }
          }
          if(id===605||id===606){
            const el=main.locator('details.check-question summary').first()
            await press(el)
            check(await el.evaluate(e=>e.parentElement.open)===(px===17),id)
            record('open',px===17)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('37.6 KB'),[url,label])
          const result=await p.evaluate(async path=>{
            const res=await fetch(path,{cache:'no-store'})
            if(!res.ok)throw Error(path)
            const blob=await res.arrayBuffer()
            const hash=await crypto.subtle.digest('SHA-256',blob)
            return [blob.byteLength,Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')]
          },url)
          check(result[1]===cases.package,result)
          links.push([width,id,url.slice(base.length),...result])
        }
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
