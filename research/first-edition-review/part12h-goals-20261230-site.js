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
          const box=main.locator('.attention-steps')
          const fmt=n=>n==null?'—':n.toFixed(6)
          const pair=arr=>arr?'['+arr.map(fmt).join(', ')+']':'—'
          for(const [j,mode] of ['wide','reverse','narrow'].entries()){
            await press(box.locator('.tools').first().locator('button').nth(j))
            for(const [i,steps] of cases.variants[mode].entries()){
              await press(box.locator('.queries button').nth(i))
              check(await box.locator('.blocks button').count()===steps.length,[i,mode])
              for(const [k,step] of steps.entries()){
                await press(box.locator('.blocks button').nth(k))
                const got=await box.evaluate(el=>[
                  Array.from(el.querySelectorAll('[aria-pressed=true]'),e=>e.textContent),
                  Array.from(el.querySelectorAll('.kv b'),e=>e.textContent),
                  el.querySelector('.result').textContent])
                const [m,ell,u]=step.state||[]
                const last=k===steps.length-1
                const label=step.output?(last?'全行输出':'只看已读部分，u 除以 ℓ')+pair(step.output):
                    (last?'整行没有可见键。按约定输出 [0, 0]，没有概率分布。':'还没有读到可见键，保留空状态，继续看下一块。')
                const expected=[
                  [String(i),['宽 3','宽 3 倒序','宽 2'][j],'键 '+step.keys.join('、')],
                  [step.use.join('、')||'无',...step.scales.map(fmt),fmt(m),fmt(ell),pair(u)],label]
                check(JSON.stringify(got)===JSON.stringify(expected),[i,mode,k,got,expected])
                check(await box.evaluate(el=>Array.from(el.querySelectorAll('.kv,button,.result')).every(e=>e.scrollWidth<=e.clientWidth+1)),[width,px,i,mode,k])
                record(mode,i,k,got)
                if(mode==='wide'&&last&&i===(px===17?2:4))await capture(box,'row'+px)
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
