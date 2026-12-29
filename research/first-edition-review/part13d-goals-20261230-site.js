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
          const box=main.locator('.block-ownership')
          const route=box.locator('.route button')
          const pool=box.locator('.pool button')
          for(const [key,r] of Object.entries(cases.variants)){
            await press(route.nth(Number(key)-1))
            const got=await box.evaluate(e=>[
              e.querySelector('.route [aria-pressed=true]').innerText,
              Array.from(e.querySelectorAll('.requests .kv'),v=>Array.from(v.children,x=>x.textContent.trim())),
              Array.from(e.querySelectorAll('.pool button'),b=>Array.from(b.querySelectorAll('strong,.kv>span,b'),x=>x.textContent.trim())),
              Array.from(e.querySelectorAll('.result .kv b'),v=>v.innerText)])
            const expected=[key,r.requests.map(x=>[x.name+' → ['+x.table.join(', ')+']','已处理 '+x.n+(x.pending?' · 待处理 '+x.pending:'')]),
              r.blocks.map((b,i)=>['块 '+i,b.refs+' 引用',...b.slots.map(x=>x??(b.refs?'空槽':'空闲'))]),
              [r.valid+' B',r.bytes+' B','320 B']]
            check(JSON.stringify(got)===JSON.stringify(expected),[key,got,expected])
            record(key,got)
            for(const [i,b] of r.blocks.entries()){
              await press(pool.nth(i))
              const label=(await box.locator('.result>b').textContent()).trim()
              check(label==='块 '+i+' · '+(b.reads.join('，')||'可重新分配'),[key,i,label])
              check(await box.evaluate(e=>Array.from(e.querySelectorAll('button,.kv,.cells b,.result')).every(x=>x.scrollWidth<=x.clientWidth+1)),[key,width,px,i])
              record('owner',key,i,label)
              if(key===(px===17?'7':'6')&&i===2)await capture(box,'pool'+px)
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
