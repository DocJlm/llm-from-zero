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
          const cmds=["python -E -B -X utf8 labs/121-small-lm-project/run_cpu_pair.py --output my-pair","python -X utf8 labs/121-small-lm-project/prepare_v1.py --index labs/121-small-lm-project/data/author-v1/records.jsonl --output labs/121-small-lm-project/results/my-data\npython -I -X utf8 labs/121-small-lm-project/verify_prepared_v1.py --index labs/121-small-lm-project/data/author-v1/records.jsonl --prepared labs/121-small-lm-project/results/my-data --output labs/121-small-lm-project/results/my-data-audit.json"]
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
          const find=k=>main.locator('.slm-lab[data-small-lm-mode="'+k+'"]')
          const materials=find('materials'),samples=find('generation'),trace=main.locator('.pair-trace')
          const pick=(box,i,v)=>box.locator('select').nth(i).selectOption(String(v))
          const read=async box=>JSON.parse(await box.locator('.slm-record pre').textContent()).record
          for(const box of [materials,samples])await press(box.locator('footer button'))
          for(const v of d.materials){
            await pick(materials,0,v.id)
            const r=await read(materials)
            check(same(r,v)&&await materials.locator('.slm-equality strong').textContent()===(v.arms_identical?'相同':'不同'),v.id)
            record('materials',v.id,v.raw_records,v.arms_identical)
          }
          await press(trace.locator('header button'))
          for(const row of s.records){
            await pick(trace,0,row.step)
            for(const rank of [0,1])for(const key of ['reset','restored']){
              await pick(trace,1,rank)
              await pick(trace,2,key)
              const draws=row.samples[rank][key]
              const shown=await trace.locator('.line.selected span').allTextContents()
              check(same(shown,draws.map(a=>a.join(' · ')))&&await trace.locator('.match').evaluate(e=>e.classList.contains('miss'))===(key==='reset'),[row.step,rank,key])
              record('draws',row.step,rank,key,draws)
              if(row.step===2&&rank===0&&key==='reset'&&px===17)await capture(trace,'draws')
            }
          }
          for(const v of d.samples){
            await pick(samples,0,v.condition);await pick(samples,1,v.id)
            const steps=await samples.evaluate(async el=>{
              const slider=el.querySelector('input[type=range]')
              const out=[]
              for(let i=1;i<=32;i++){
                slider.value=String(i);slider.dispatchEvent(new Event('input',{bubbles:true}))
                await Promise.resolve()
                const r=JSON.parse(el.querySelector('.slm-record pre').textContent).record
                const label=el.querySelector('.slm-selected strong').textContent
                if(!label.startsWith('ID '+r.current_step.sampled_id+' '))throw Error(label)
                out.push(r.current_step)
              }
              return out
            })
            const r=await read(samples)
            check(same(steps,v.trace)&&r.full_output.sha256===v.raw_sha256&&r.full_output.raw_hex===v.raw_hex,[v.id,v.condition])
            for(const e of steps)record('sample',v.condition,v.id,e.step,e.sampled_id)
            if(v.condition==='retain'&&v.id==='long-note'&&px===22)await capture(samples,'sample')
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
