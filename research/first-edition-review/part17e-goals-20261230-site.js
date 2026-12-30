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
          const cmds=["python -X utf8 labs/119-failure-evidence/interpret_v2.py --input labs/119-failure-evidence/normal-scenarios-v1.json --output labs/119-failure-evidence/results/my-interpretation-v2\npython -B -X utf8 labs/119-failure-evidence/interpret_v2.py --input labs/119-failure-evidence/boundary-scenarios-v2.json --output labs/119-failure-evidence/results/my-boundary-v2"]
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
          const find=k=>main.locator('.fe-lab[data-failure-mode="'+k+'"]')
          const choose=(box,i,v)=>box.locator('select').nth(i).selectOption(String(v))
          const read=async box=>JSON.parse(await box.locator('.fe-record pre').textContent())
          const old=find('archive'),box=find('intervals')
          await press(old.locator('footer button'))
          await press(box.locator('footer button'))
          for(const v of d.archive.cases){
            await choose(old,0,v.id)
            const r=await read(old)
            check(same(r.result,v)&&same(r.sources,d.sources),v.id)
            record('archive',v.id,v.evidence.length)
          }
          const verdict=(value,i)=>value===null?'临界位置，需精度复核':i?value?'支持所设范围内等效':'尚不支持等效':value?'拒绝零差异':'未拒绝零差异'
          for(const {alpha,cases:examples} of s.views){
            await choose(box,1,alpha)
            for(const v of examples){
              await choose(box,0,v.id)
              for(const digits of [4,8]){
                await choose(box,2,digits)
                const r=await read(box)
                check(same(r.result,v)&&r.sources.core_sha256===s.core_sha256,[alpha,v.id,r.result.id])
                const flags=[v.zero_test.reject,v.equivalence_test.reject_union_null]
                const tests=[v.zero_test,v.equivalence_test]
                const shown=await box.locator('.fe-decisions strong').allTextContents()
                check(same(shown,flags.map(verdict)),[flags,shown])
                const values=await box.locator('.fe-decisions p').allTextContents()
                const endpoints=await box.locator('line.fe-interval').evaluateAll(nodes=>nodes.map(el=>['x1','x2'].map(k=>Number(el.getAttribute(k)))))
                for(const [i,test] of tests.entries()){
                  const label=Math.round(100*test.interval_level)+'% 区间 ['+test.interval.map(v=>v.toFixed(digits)).join(', ')+']'
                  check(values[i]===label&&test.interval.every((v,j)=>Math.abs(310+400*v-endpoints[i][j])<1e-8),[label,values[i],endpoints[i]])
                }
                if(alpha===.05&&v.id==='inside'&&px===17&&digits===4)await capture(box,'inside')
                if(alpha===.05&&v.id==='outside'&&px===22&&digits===8)await capture(box,'outside')
                record('interval',alpha,v.id,digits,...flags)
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
          const bytes=cases.packages[url.slice(base.length)].bytes
          const [divisor,unit]=bytes<1000?[1,'B']:bytes<999950?[1e3,'KB']:bytes<999950000?[1e6,'MB']:[1e9,'GB']
          check(label.includes('ZIP '+Math.round(bytes/(divisor/10))/10+' '+unit),[url,label])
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
