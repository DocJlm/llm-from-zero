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
          const box=main.locator('.ddp-coordinate')
          const menu=box.locator('select')
          check(await menu.locator('option').count()===54,id)
          for(const [number,label] of ['A','B'].entries()){
            await press(box.locator('button').nth(number))
            await menu.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
            for(const [i,r] of cases.variants[label].entries()){
              if(touch)await menu.selectOption(String(i))
              else await menu.press(i===0?'Home':'ArrowDown')
              const got=await box.evaluate(e=>[Number(e.querySelector('select').value),e.querySelector('button[aria-pressed=true]').innerText[0],
                e.querySelector('.name').innerText,...Array.from(e.querySelectorAll('.stage b,.result b'),x=>x.innerText)])
              const name=i>=48?'head.bias['+(i-48)+']':(i<24?'embedding.weight':'head.weight')+'['+Math.floor((i%24)/4)+','+i%4+']'
              const fixed=x=>x.toFixed(8)
              const expected=[i,label,name,...[...r.before,...r.initial,...r.first,...r.sync,...r.updated,r.reference,r.expected].map(fixed),
                Math.abs(r.sync[1]-r.reference).toExponential(3)]
              check(JSON.stringify(got)===JSON.stringify(expected),[got,expected])
              record(label,i,got.slice(2))
              if(label==='B'&&i===(px===17?53:4)){
                const measured=await menu.evaluate(el=>{
                  const style=getComputedStyle(el)
                  const ctx=document.createElement('canvas').getContext('2d')
                  ctx.font=style.fontSize+' '+style.fontFamily
                  return [Math.ceil(Math.max(...Array.from(el.options,o=>ctx.measureText(o.label).width))),el.clientWidth-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight)]
                })
                check(measured[0]+18<=measured[1],[width,px,measured])
                await capture(box,'ddp'+px)
              }
            }
          }
          const shares=main.locator('.shares')
          const fmt=v=>(v<0?'−':'')+Math.abs(v).toFixed(8)
          for(const [j,data] of cases.scores.entries()){
            await shares.locator('select').first().selectOption(String(j))
            for(let t=0;t<3;t++){
              await shares.locator('select').last().selectOption(String(t))
              const r=data.rows[t]
              const got=await shares.evaluate(e=>[...Array.from(e.querySelectorAll('.slot'),s=>s.innerText),
                ...Array.from(e.querySelectorAll('.sub strong,.early,.final'),s=>s.innerText),!!e.querySelector('.empty')])
              const expected=r?[...r.divisors.map(d=>d?'1/'+d:'—'),...r.shares,...r.early.map(fmt),fmt(r.first),false]:
                [...Array(8).fill('—'),true]
              check(JSON.stringify(got)===JSON.stringify(expected),[data.bits,t,got,expected])
              record('shares',j,t,got)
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
          check(label.includes(url.includes('rank-shares')?'120.7 KB':'2.7 MB'),[url,label])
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
