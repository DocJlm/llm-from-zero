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
          const question=main.locator('details summary').filter({hasText:'展开解答'}).last()
          await press(question)
          check(await question.evaluate(e=>e.parentElement.open)===(px===17),id)
          record('exercise',px===17)
          if(id===903){
            const link=main.locator('a[href$="rotary-and-long-context#second-block-probabilities"]')
            check(await link.count()===1&&await link.evaluate(el=>el.href)===base+slugs[904]+'#second-block-probabilities','lesson 903 link')
          }else{
            const box=main.locator('.second-block')
            let previous={}
            for(const r of cases.variants){
              if(previous.mode!==r.mode) await box.getByRole('combobox').selectOption(r.mode)
              if(previous.position!==r.position) await hit(box,r.position===3?'3 · 注意力':'4 · 记录')
              if(previous.head!==r.head) await hit(box,'查询头 '+r.head)
              previous=r
              const shown=await box.evaluate(e=>{
                const all=s=>[...e.querySelectorAll(s)]
                return {
                  title:e.querySelector('strong').innerText,
                  note:e.querySelector('.coordinate').innerText,
                  mode:e.querySelector('select').value,
                  labels:all('dt').map(t=>t.innerText),
                  values:all('dd span:first-child').map(t=>t.innerText),
                  bars:all('.track').map(el=>el.firstElementChild.getBoundingClientRect().width/el.getBoundingClientRect().width),
                  active:all('button[aria-pressed=true]').map(t=>t.innerText),
                  overflow:e.scrollWidth-e.clientWidth,
                  min:Math.min(...all('button,select').map(i=>i.getBoundingClientRect().height))
                }
              })
              check(shown.title==='查询头 '+r.head+' → 键值头 '+r.kv&&shown.mode===r.mode,shown)
              check(shown.note==='旋转坐标 '+r.coordinate+' · 看见 '+(r.last+1)+' 个键',shown)
              check(shown.overflow<=1&&shown.min>=44&&shown.active.length===2&&
                shown.active[0].startsWith(String(r.position))&&shown.active[1]===String(r.head),shown)
              check(shown.labels.join('/')==='0 · <bos>/1 · 我/2 · 学习/3 · 注意力/4 · 记录',shown)
              for(const [i,p] of r.probabilities.entries()){
                check(shown.values[i]===(i>r.last?'已遮住':(100*p).toFixed(2)+'%')&&Math.abs(shown.bars[i]-p)<.001,shown)
              }
              record(r.mode,r.position,r.head,r.last)
              if(r.position===3&&r.head===0&&((px===17&&r.mode==='mask')||(px===22&&r.mode==='standard'))){
                await capture(box,r.mode)
              }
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
          check(label.includes('504.8 KB'),[url,label])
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
