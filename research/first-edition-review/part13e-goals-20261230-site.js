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
          const box=main.locator('.batch-round')
          const mode=box.getByRole('combobox')
          const sizes=box.locator('.caps button')
          const rounds=box.getByRole('slider')
          for(const [key,frames] of Object.entries(cases.variants)){
            const [policy,cap]=key.split('-')
            await mode.selectOption(policy)
            await press(sizes.nth(cap==='12'?0:1))
            check(Number(await rounds.getAttribute('max'))===frames.length,[key,frames.length])
            await rounds.press('Home')
            for(const [i,r] of frames.entries()){
              if(i) await rounds.press('ArrowRight')
              check(Number(await rounds.inputValue())===i+1,[key,i])
              const got=await box.evaluate(el=>[
                [el.querySelector('select').selectedOptions[0].textContent,el.querySelector('[aria-pressed=true]').innerText,el.querySelector('output').textContent],
                Array.from(el.querySelectorAll('.requests div'),row=>Array.from(row.children,x=>x.textContent.trim())),
                el.querySelector('.waiting')?.textContent.trim()||'',
                Array.from(el.querySelectorAll('.result b'),x=>x.textContent.trim())])
              const expected=[[policy==='continuous'?'按轮接纳':'锁住整批',cap+' 槽',String(i+1)],
                r.rows.map(x=>[x.id+' · '+x.status,'本轮输入 '+x.input,'累计输出 '+x.output,'已处理位置 '+x.cached]),
                r.wait?'C 在等 · '+r.wait:'',
                ['['+r.offsets.join(', ')+']',r.before+' + '+r.added+' = '+(r.before+r.added),String(r.freed),
                 (Number(cap)-r.reserved)+' / '+cap+' 槽']]
              check(JSON.stringify(got)===JSON.stringify(expected),[key,i,got,expected])
              check(await box.evaluate(e=>Array.from(e.querySelectorAll('button,.kv,.requests div,.requests span')).every(x=>x.scrollWidth<=x.clientWidth+1)),[width,px,key,i])
              record(key,i,got)
              if(i===1&&key===(px===17?'continuous-12':'continuous-10'))await capture(box,'batch'+px)
            }
          }
          await press(sizes.nth(0))
          await rounds.press('End')
          await mode.selectOption('continuous')
          const end=await rounds.inputValue()
          check(end==='4','clamp')
          record('clamp',end)
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes(url.includes('inference-cpu-record')?'175.8 KB':'222.7 KB'),[url,label])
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
