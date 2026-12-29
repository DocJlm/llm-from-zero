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
          const box=main.locator('.shared-logits')
          check(await main.locator('#one-shared-weight').count()===1,id)
          const fix=n=>(n||0).toFixed(4)
          const pct=n=>(n*100).toFixed(2)+'%'
          const trend=(b,c)=>b===c?'不变':c>b?'上升':'下降'
          const inputs=box.locator('select')
          for (const r of cases.variants){
            await inputs.first().selectOption(String(r.start))
            await inputs.last().selectOption(String(r.reward))
            const selected='ABC'.indexOf(r.chosen)
            await press(box.locator('button').nth(selected))
            const got=await box.evaluate(el=>{
              const texts=sel=>Array.from(el.querySelectorAll(sel),n=>n.textContent)
              return [texts('.logits'),texts('.probs'),texts('.term'),texts('.score'),texts('.direction'),texts('.parameter'),
                texts('.summary'),texts('button[aria-pressed=true]'),
                Array.from(el.querySelectorAll('select,button')).every(e=>e.getBoundingClientRect().height>=44),
                ![el,...el.querySelectorAll('.candidate,.kv,.result')].some(n=>n.scrollWidth-n.clientWidth>1)]
            })
            const slopes=[1,2,0]
            const k=slopes[selected]
            const summary=r.chosen+' 的原始分数'+trend(k*r.old,k*r.new)+'，概率'+trend(r.before[selected],r.after[selected])+'。'
            const expected=[slopes.map(v=>fix(r.old*v)+' → '+fix(r.new*v)),r.before.map((v,i)=>pct(v)+' → '+pct(r.after[i])),
              r.terms.map(fix),[fix(r.score)],[fix(r.score*r.reward)],[fix(r.old)+' → '+fix(r.new)],
              [summary],['选 '+r.chosen],true,true]
            check(JSON.stringify(got)===JSON.stringify(expected),[got,expected])
            record(r.start,r.chosen,r.reward,got[4][0],summary)
            if(r.reward===3 && r.start===1 && (px===22&&r.chosen==='A'||px===17&&r.chosen==='C'))await capture(box,r.chosen)
          }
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
