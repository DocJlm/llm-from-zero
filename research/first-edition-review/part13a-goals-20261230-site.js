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
          const box=main.locator('.request-trace')
          const modes=box.locator('.modes button')
          const buttons=box.locator('.positions button')
          const rounded=(x,n=4)=>String(Number(x.toFixed(n)))
          for(const [index,key] of ['greedy','base','filtered','truncated'].entries()){
            const rows=cases.variants[key]
            await press(modes.nth(index))
            check(await buttons.count()===rows.length,key)
            if(index>=2){
              const active=await box.locator('.positions [aria-pressed=true]').innerText()
              check(Number(active)===rows.length,[key,active])
              record('clamp',key,active)
            }
            for(const [i,r] of rows.entries()){
              await press(buttons.nth(i))
              const got=await box.evaluate(el=>[
                el.querySelector('.modes [aria-pressed=true]').innerText,
                el.querySelector('.positions [aria-pressed=true]').innerText,
                Array.from(el.querySelectorAll('.prefix span'),n=>n.innerText),
                Array.from(el.querySelectorAll('.math b,.result b'),n=>n.textContent.trim())])
              const expected=[['贪心','原分布采样','过滤后采样','只选两枚'][index],String(i+1),r.prefix,
                [r.ids.at(-1)+' · '+r.token,rounded(r.raw*100,2)+'%',
                 ...(r.bounds?[rounded(r.draw,6),'['+r.bounds.map(x=>rounded(x)).join(', ')+')']:['原始分数最高']),
                 r.ids.join(' · '),r.visible,r.status]]
              check(JSON.stringify(got)===JSON.stringify(expected),[key,i,got,expected])
              check(await box.evaluate(e=>Array.from(e.querySelectorAll('button,.kv,.prefix')).every(x=>x.scrollWidth<=x.clientWidth+1)),
                    [width,px,key,i])
              record(key,i,got)
              if(key==='base'&&i===(px===17?3:11))await capture(box,'trace'+px)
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
