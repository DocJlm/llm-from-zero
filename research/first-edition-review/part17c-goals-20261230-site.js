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
          const cmds=["python -X utf8 labs/117-replication-target/fetch_source_v1.py --output-dir .references/lab117-reader-v1\npython -X utf8 labs/117-replication-target/replicate_v1.py --layers .references/lab117-reader-v1/layers.py --output labs/117-replication-target/results/my-first-run","python -B -X utf8 labs/117-replication-target/inspect_rows.py --report research/first-edition-review/part17-lab117/challenge.json"]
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
          const find=k=>main.locator('.rt-lab[data-replication-mode="'+k+'"]')
          const pick=(box,i,v)=>box.locator('select').nth(i).selectOption(v)
          const read=async box=>JSON.parse(await box.locator('.rt-record pre').textContent())
          const probe=find('sensitivity')
          await press(probe.locator('footer button'))
          for(const fixture of ['original','challenge']){
            await pick(probe,0,fixture)
            const input=fixture==='original'?d:s.challenge
            for(const adapter of ['nonzero','zero']){
              await pick(probe,1,adapter)
              const row=input.cases.find(v=>v.dtype==='float64'&&v.merge_weights&&!v.fan_in_fan_out&&v.zero_b_control===(adapter==='zero'))
              for(const choice of ['missing','double','declared']){
                await pick(probe,2,choice)
                const {fixture:data,result:r,sources}=await read(probe)
                const expected=choice==='declared'?row.states[0].output_comparison:row.sensitivity_controls.find(v=>v.reference_variant===choice).comparison
                const count=expected.coordinate_pass.flat().filter(Boolean).length
                check(same(data,input.fixture)&&same(sources,input.sources)&&same(r.comparison,expected)&&same(r.actual,row.states[0].output),[fixture,adapter,choice])
                check(r.passed_coordinates===count&&(await probe.locator('.rt-verdict').textContent()).includes(count+' / 6'),[choice,count])
                if(fixture==='challenge'&&choice==='missing'&&adapter==='nonzero'&&px===17)await capture(probe,'probe')
                record('probe',fixture,adapter,choice,count)
              }
            }
          }
          const trace=find('trace')
          await press(trace.locator('footer button'))
          for(const run of d.cases.filter(v=>!v.zero_b_control)){
            const {dtype,merge_weights:merge,fan_in_fan_out:fan}=run
            for(const [i,v] of [dtype,merge?'yes':'no',fan?'transposed':'standard'].entries())await pick(trace,i,v)
            for(const [i,state] of run.states.entries()){
              await press(trace.locator('.rt-steps button').nth(i))
              const {result:r}=await read(trace)
              const labels=await trace.locator('.rt-current dd').allTextContents()
              check(same(r.current,state)&&r.step===state.operation&&state.passed&&labels[1]===String(state.merged)&&labels[2]===state.stored_weight_shape.join(' × '),[dtype,merge,fan,i,labels])
              if(dtype==='float32'&&merge&&fan&&i===2&&px===22)await capture(trace,'trace')
              record('trace',dtype,merge,fan,i,state.merged,state.training)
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
