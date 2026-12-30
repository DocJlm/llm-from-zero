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
          const cmds=["python -B -X utf8 labs/122-capability-project/pair_answers.py capability-project-v2.zip"]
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

          const scoresBox=main.locator('[data-capability-mode=outcomes]'),old=main.locator('[data-capability-mode=retention]'),pairs=main.locator('.answer-pairs')
          const configure=async(box,values)=>{
            for(const [i,v] of values.entries())await box.locator('select').nth(i).selectOption(v)
          }
          for(const [model,split,nll,counts] of s){
            await configure(scoresBox,[model,split])
            const values=await scoresBox.locator('.cap-values strong').allTextContents()
            const shown=(await scoresBox.locator('.cap-outcomes strong').allTextContents()).map(Number)
            check(same(values,nll.map(x=>x.toFixed(6)))&&same(shown,counts),[model,split,values,shown])
            record('loss',model,split,...values)
          }
          if(!await old.isVisible())await press(main.locator('summary').filter({hasText:'按保留、丢失、新增'}))
          for(const {spec,units} of d){
            await configure(pairs,spec)
            await configure(old,spec)
            for(const [mode,c] of Object.entries(units)){
              const button=pairs.locator('[data-unit='+mode+']')
              await press(button)
              const status=await pairs.locator('.retention').textContent()
              check(await button.getAttribute('aria-pressed')==='true'&&(c.before?status.includes(c.kept.length+'/'+c.before):status.includes('无法计算')),[spec,mode,status])
              const visible=await pairs.evaluate(e=>[...e.querySelectorAll('[data-side]')].map(n=>n.textContent.trim().split(' ').slice(0,3).join(' ')))
              check(same(visible,[c.before+' / '+c.n,c.after+' / '+c.n]),visible)
              for(const key of ['kept','lost','gained','neither']){
                check(Number(await pairs.locator('[data-cell='+key+']').textContent())===c[key].length,[spec,mode,key])
              }
              record('unit',...spec,mode,c.before,c.after,c.retention)
              if(px===17&&spec.join()==='lora-17081,train,copy'&&mode==='both')await capture(pairs.locator('.results'),'both')
            }
            const c=units.question
            for(const cell of ['kept','lost','gained','neither']){
              await press(old.locator('[data-cell='+cell+']'))
              const row=await old.locator('.cap-record pre').evaluate(e=>JSON.parse(e.textContent).record)
              check(row.cell===cell&&same(row.ids.slice().sort(),c[cell].slice().sort()),[spec,cell,row.ids])
              const picker=old.locator('select').nth(3)
              check(row.pair.retained_among_base_correct===c.retention&&await picker.isDisabled()===!row.ids.length,[spec,cell,'denominator'])
              if(row.ids.length){
                check(row.before.id===row.after.id&&row.before.id===row.selected&&row.question.id===row.selected,row.selected)
                check((await old.locator('.cap-question h4').textContent()).includes(row.selected),row.selected)
              }else check(await old.locator('.cap-empty').count()===1,'empty')
              record('old',...spec,cell,row.ids.length)
              if(px===22&&spec.join()==='lora-17081,train,copy'&&cell==='lost')await capture(old,'lost')
            }
          }
          await press(pairs.locator('header button'))
          check(await pairs.locator('[data-unit=question]').getAttribute('aria-pressed')==='true'&&await pairs.locator('select').first().inputValue()==='lora-17081','reset')
          record('reset')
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
