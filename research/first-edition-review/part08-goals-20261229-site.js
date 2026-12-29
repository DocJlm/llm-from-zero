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
          const question=main.locator('details summary').filter({hasText:'查看解答'}).first()
          await press(question)
          check(await question.evaluate(e=>e.parentElement.open)===(px===17),id)
          record('exercise',px===17)
          if(id===802){
            const box=main.locator('.dedup-pair')
            const threshold=box.getByRole('slider')
            for(const [i,[num,den]] of cases.counts.entries()){
              await box.locator('select').selectOption(String(i))
              for(const cut of [85,Math.floor(num*100/den),Math.floor(num*100/den)+1]){
                await threshold.fill(String(cut))
                const score=await box.locator('.score').innerText()
                const note=await box.locator('.result').innerText()
                check(score.includes((num*100/den).toFixed(2)+'%'),score)
                const pass=num*100>=den*cut
                check(note.includes(pass?'规则连边':'规则不连边'),[cut,note])
                record('cut',i,cut,pass)
              }
            }
            const cards=main.locator('.parallel-cards')
            for(const [i,scores] of cases.scores.entries()){
              if(i===0||i===1||i===7)await hit(cards, i===0?'按行号':i===1?'按英文':'按编号')
              if(i>=1&&i<=6)await cards.locator('select').selectOption(String(i-1))
              const actual=await cards.locator('.scores b').allInnerTexts()
              check(actual.join()===scores.map(x=>x+'/6').join(),[actual,scores])
              record('cards',i)
            }
          }
          if(id===803){
            const box=main.locator('.mixture-budget')
            const slider=box.getByRole('slider')
            for(const [key,samples] of Object.entries(cases.table)){
              await box.locator('select').selectOption(key)
              for(const [n,doc,pos,fresh,count,...counts] of samples){
                if(n===1)await slider.press('Home')
                else if(n===78&&!touch)await slider.press('ArrowRight')
                else await hit(box,String(n))
                check(Number(await slider.inputValue())===n,[key,n])
                const detail=await box.locator('.event').innerText()
                check(detail.includes(doc+' · 第 '+(pos+1)+' 个目标')&&detail.includes(fresh?'首次读到':'以前读过'),detail)
                const total=await box.locator('[role=status] b').allInnerTexts()
                const values=await box.locator('dd').allInnerTexts()
                check(total.join()===[count,n-count].join()&&values.join()===counts.map(x=>x+' 次').join(),[n,total,values])
                check(await box.evaluate(e=>e.scrollWidth<=e.clientWidth+1&&
                  [...e.querySelectorAll('button')].every(b=>b.scrollWidth<=b.clientWidth+1)),[n,width,px])
                record(key,n)
                if(px===(touch?22:17)&&n===78&&key!=='uniform_documents')await capture(box,key)
              }
            }
          }
          if(id===805||id===806){
            const graph=main.locator('img[src*="images/training/"]').first()
            await graph.scrollIntoViewIfNeeded()
            await graph.evaluate(e=>e.decode())
            check(await graph.evaluate(e=>e.naturalWidth>0&&e.alt.length>8),id)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes(url.includes('parallel-pairs')?'8 KB':'3.2 MB'),[url,label])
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
