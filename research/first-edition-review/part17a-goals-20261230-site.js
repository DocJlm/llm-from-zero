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
          const cmds=["python -X utf8 labs/115-research-question/summarize_v1.py --input labs/115-research-question/author-cases-v1.json --output labs/115-research-question/results/my-count","python -B -X utf8 labs/115-research-question/compare_weights.py --a 11000000 --b 00001110\npython -B -X utf8 labs/115-research-question/compare_weights.py --a 11000000 --b 00001111"]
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
          const get=kind=>main.locator('.rq-lab[data-research-mode="'+kind+'"]')
          const read=async box=>JSON.parse(await box.locator('.rq-record pre').textContent())
          for(const k of ['weights','states']){
            const box=get(k)
            await press(box.locator('footer button'))
            for(const choice of (k==='weights'?['question','parent']:['timeout','not_run','success','failure'])){
              await box.locator('select').selectOption(choice)
              const {result:r,sources}=await read(box)
              const row=s.states[k==='states'?choice:'timeout']
              check(same(sources,d.sources)&&!r.model_execution&&r.question_weighted_difference===row[0]&&r.equal_parent_difference===row[1]&&same(r.difference_bounds,row[2]),[choice,r.difference_bounds])
              check(r.difference===(choice==='parent'?row[1]:row[0]),choice)
              if(choice==='not_run'&&px===22)await capture(box,'unrun')
              record(k,choice,r.difference)
            }
          }
          const box=main.locator('.reversal')
          await press(box.locator('.title button'))
          const cells=box.locator('.grid.body button')
          const checkPair=async(a,b,x,y)=>{
            const shown=await box.locator('.scores strong').allTextContents()
            const signed=v=>v==='0'?v:v.startsWith('-')?'−'+v.slice(1):'+'+v
            check(same(shown,[signed(x),signed(y)])&&await box.getAttribute('data-pair')===a+'|'+b,[a,b,x,y,shown])
          }
          await checkPair('11000000','00001110','1/8','-1/12')
          if(px===17)await capture(box,'flip')
          await press(cells.nth(15))
          await checkPair('11000000','00001111','1/4','0')
          await press(box.locator('.tools button').first())
          await checkPair('00001111','11000000','-1/4','0')
          record('toggle',15)
          for(const [u,v,x,y,n] of s.cells){
            const bits=delta=>'1'.repeat(Math.max(0,delta)).padEnd(4,'0')
            const a=bits(-u)+bits(-v),b=bits(u)+bits(v)
            const flags=await box.evaluate(async(el,[a,b])=>{
              const buttons=Array.from(el.querySelectorAll('.grid.body button'))
              for(const [j,node] of buttons.entries()){
                const expected=[a,b][j%2][Math.floor(j/2)]==='1'
                if((node.getAttribute('aria-pressed')==='true')!==expected)node.click()
              }
              await Promise.resolve()
              return buttons.map(v=>v.getAttribute('aria-pressed')==='true'?'1':'0').join('')
            },[a,b])
            check(flags===Array.from(a,(v,i)=>v+b[i]).join(''),[flags,a,b])
            await checkPair(a,b,x,y)
            record('pair',u,v,x,y,n)
          }
          await press(box.locator('.tools button').last())
          await checkPair('00000000','00000000','0','0')
          record('zero')
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes(url.includes('weight-reversal')?'ZIP 10.7 KB':'ZIP 11.4 KB'),[url,label])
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
