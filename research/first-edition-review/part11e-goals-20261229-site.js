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
          const board=main.locator('.ppo-checks')
          check(await main.locator('#last-policy-check').count()===1,id)
          const slider=main.locator('.ppo-lab input')
          const baseLab=main.locator('.ppo-lab')
          for (const a of [2,-2]){
            await baseLab.locator('select').selectOption(String(a))
            await slider.press('Home')
            const measured=await slider.evaluate(async el=>{
              const root=el.closest('.ppo-lab')
              const table=[]
              for(let n=50;n<=150;n++){
                el.value=String(n)
                el.dispatchEvent(new Event('input',{bubbles:true}))
                await Promise.resolve()
                const circle=root.querySelector('circle')
                table.push([root.querySelector('output').textContent,
                  ...Array.from(root.querySelectorAll('dd'),v=>v.textContent),
                  root.querySelector('.slope').textContent,Number(circle.getAttribute('cx')),Number(circle.getAttribute('cy'))])
              }
              return table
            })
            for(const [adv,n,bounded,val,left,right] of cases.variants.scalar.filter(s=>s[0]===a)){
              const [ratio,raw,clip,value,slope,x,y]=measured[n-50]
              check(ratio===(n/100).toFixed(2)&&raw===(a*n/100).toFixed(2)&&clip===(bounded/100).toFixed(2)&&value===(val/100).toFixed(2),[adv,n,value,val])
              check(Math.abs(x-(38+(n-50)*2.5))<.001 && Math.abs(y-(89-val/4))<.001,[n,x,y])
              check(slope.startsWith('左侧斜率 '+left+'，右侧斜率 '+right+'。')&&slope.includes('折点')===(left!==right),[n,slope])
            }
            record('sweep',a,measured.length)
          }
          await slider.press('Home')
          await slider.press('ArrowRight')
          check((await baseLab.locator('output').textContent())==='0.51',id)
          if(px===17)await capture(baseLab,'clip')
          for(const plan of cases.variants.stops){
            const selects=board.locator('select')
            await selects.first().selectOption(String(plan.size))
            await selects.last().selectOption(String(plan.target))
            const got=await board.evaluate(el=>[
              ...Array.from(el.querySelectorAll('.result b'),n=>n.textContent),
              el.querySelector('.threshold').textContent,
              Array.from(el.querySelectorAll('li'),v=>[...v.children].map(n=>n.textContent)),
              [...el.querySelectorAll('select')].every(n=>n.getBoundingClientRect().height>=44),
              ![el,...el.querySelectorAll('li,.kv,.result')].some(n=>n.scrollWidth-n.clientWidth>1)])
            const want=[String(plan.index),plan.updates+' 次','0.69315',String(plan.clip),plan.logged.toFixed(5),String(plan.p),plan.final.toFixed(5),
              (1.5*plan.target).toFixed(3),plan.trace.map(([i,p,v,ok])=>['编号 '+i,'检查前 P(A) = '+p,'KL = '+v.toFixed(5),ok?'通过，执行更新':'超标，停在这里']),true,true]
            check(JSON.stringify(got)===JSON.stringify(want),[got,want])
            record('stop',plan.size,plan.target,plan.index,plan.updates,got[4],got[6])
          }
          if(px===22)await capture(board,'check')
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('8.8 MB'),[url,label])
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
