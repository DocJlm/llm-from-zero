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
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["Get-FileHash -LiteralPath .\\paper.pdf -Algorithm SHA256","python -X utf8 labs/116-evidence-reading/check_arithmetic_v1.py --input labs/116-evidence-reading/numeric-inputs-v1.json --output labs/116-evidence-reading/results/my-arithmetic"]
          const blocks=main.locator('div.language-powershell')
          check(await blocks.count()===cmds.length,[id,'commands'])
          for(const [i,expected] of cmds.entries()){
            const block=blocks.nth(i)
            if(!await block.isVisible())await press(block.locator('xpath=ancestor::details[1]').locator('summary').first())
            await block.hover()
            await press(block.locator('button.copy'))
            await p.waitForFunction(n=>window.copied.length===n,i+1)
            const value=await p.evaluate(n=>window.copied[n],i)
            check(value.trimEnd()===expected,[i,value.slice(0,120),expected.slice(0,120)])
            record('command',i,value.trimEnd())
          }


          const d=cases.variants,s=cases.scores
          const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
          const section=k=>main.locator('.re-lab[data-evidence-mode="'+k+'"]')
          const item=async (k)=>{
            const r=JSON.parse(await section(k).locator('.re-record pre').textContent())
            check(same(r.source_identities,d.sources)&&r.source===d.primary_source&&r.location===d.locations[k]&&!r.result.model_execution,[k,r.location])
            return r.result
          }
          const rates=section('rates'),form=section('formula')
          await press(rates.locator('footer button'))
          await press(form.locator('footer button'))
          for(const basis of ['throughput','time']){
            await rates.locator('select').selectOption(basis)
            const r=await item('rates'),frac=basis==='throughput'?'106/325':'106/431'
            check(r.selected_fraction===frac&&r.rates.method_over_baseline==='431/325'&&await rates.locator('.re-result strong').textContent()===(basis==='throughput'?'32.62%':'24.59%'),r)
            record('rates',basis,frac)
            if(px===17&&basis==='time')await capture(rates,'time')
          }
          for(const [n,relation,truth,printed,diff] of s.rows){
            await form.locator('select').nth(0).selectOption(String(n))
            await form.locator('select').nth(1).selectOption(relation)
            const r=await item('formula')
            check(same(await form.locator('.re-comparison strong').allTextContents(),[truth,truth,printed])&&r.difference===diff&&r.printed_matches_definition_for_this_case===(n===1),r)
            const [U,V]=[r.bases.U,r.bases.V]
            const dot=(x,y)=>x.reduce((a,v,i)=>a+v*y[i],0)
            check(V.every((v,i)=>Math.abs(dot(v,v)-1)<1e-10&&Math.abs(dot(v,U[i])-r.singular_values[i])<1e-10),r)
            record('formula',n,relation,truth,printed,diff)
            if(px===22&&n===2&&relation==='tilted')await capture(form,'tilted')
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('ZIP 16.1 KB'),[url,label])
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
