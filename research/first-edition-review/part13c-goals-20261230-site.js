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
          const box=main.locator('.cache-positions')
          let last=''
          for(const [key,r] of Object.entries(cases.variants)){
            const [schedule,win,q]=key.split(':')
            if(last!==schedule+win){
              await press(box.locator('.plans button').nth(schedule==='2+3+2'?1:0))
              await press(box.locator('.rules button').nth(Number(win)))
              last=schedule+win
            }
            await press(box.locator('.queries button').nth(Number(q)))
            const got=await box.evaluate(el=>[
              Array.from(el.querySelectorAll('[aria-pressed=true]'),v=>v.innerText),
              Array.from(el.querySelectorAll('.slots div'),v=>[Number(v.querySelector('b').innerText),v.querySelector('span').innerText]),
              Array.from(el.querySelectorAll('.kv b'),v=>v.textContent.trim())])
            const expected=[[schedule,win==='1'?'窗口 4':'全历史',q],r.slots.map((s,i)=>[i,s]),
              [r.start+1===r.end?String(r.start):r.start+' 到 '+(r.end-1),
               ...[r.returned,r.visible,r.kept].map(a=>a.join('、')),String(r.end),r.retained+' B',r.held+' B']]
            check(JSON.stringify(got)===JSON.stringify(expected),[key,got,expected])
            check(await box.evaluate(e=>Array.from(e.querySelectorAll('button,.kv,.slots div')).every(x=>x.scrollWidth<=x.clientWidth+1)),[key,width,px])
            record(key,got)
            if(key===(px===17?'2+3+2:1:5':'3+2+1+1:0:6'))await capture(box,'cache'+px)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('222.7 KB'),[url,label])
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
