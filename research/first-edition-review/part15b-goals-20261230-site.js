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
          const box=main.locator('.prompt-capacity')
          const groups=box.locator('.choices')
          for(const [k,[cap,gap]] of Object.entries(cases.scores)){
            const [v,h,t,r]=k.split('-').map(Number)
            for(const [i,c] of [v,h,t,[24,64,128].indexOf(r)].entries()){
              const el=groups.nth(i).locator('button').nth(c)
              if(await el.getAttribute('aria-pressed')!=='true')await press(el)
              check(await el.getAttribute('aria-pressed')==='true',[k,i,c])
            }
            const a=cases.variants[[v,h,t].join('-')]
            const expected=[a.count,a.bare,a.n,'['+a.card.join(', ')+')',cap,'512 − '+a.n+' − '+r+' = '+gap,(gap<0?'超出 '+(-gap):'还剩 '+gap)+' 个位置'].map(String)
            const got=await box.locator('.kv b,.total,.verdict').allInnerTexts()
            check(JSON.stringify(got)===JSON.stringify(expected),[k,got,expected])
            const [left,breadth,room,ok]=await box.evaluate(el=>{
              const rect=s=>el.querySelector(s).getBoundingClientRect()
              const bar=rect('.ruler'),card=rect('.card'),scale=512/bar.width
              return [(card.left-bar.left)*scale,card.width*scale,rect('.room').width*scale,
                Array.from(el.querySelectorAll('button,.time,.result,.event,.kv,.total,.key')).every(v=>v.scrollWidth<=v.clientWidth+1)]
            })
            check(ok&&Math.abs(left-a.card[0])<.15&&Math.abs(breadth-50)<.15&&Math.abs(room-cap)<.15,[width,px,k,left,breadth,room,ok])
            record(k,got,[left,breadth,room].map(Math.round))
            if(k===(px===17?'2-0-0-64':'2-1-0-128'))await capture(box,'size'+px)
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["python -B -m unittest discover -s labs/84-prompt-assembly -p test_assembly.py","python -B labs/84-prompt-assembly/assemble.py --out labs/runs/prompt-assembly/attempt-01"]
          const blocks=main.locator('div[class*="language-"]').filter({hasText:'labs/84-prompt-assembly'})
          check(await blocks.count()===cmds.length,[id,'commands'])
          for(const [i,expected] of cmds.entries()){
            const block=blocks.nth(i)
            await block.hover()
            await press(block.locator('button.copy'))
            await p.waitForFunction(n=>window.copied.length===n,i+1)
            const value=await p.evaluate(n=>window.copied[n],i)
            check(value.trimEnd()===expected,[i,value.slice(0,120),expected.slice(0,120)])
            record('command',i,value.trimEnd())
          }

          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('ZIP 6.2 MB'),[url,label])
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
