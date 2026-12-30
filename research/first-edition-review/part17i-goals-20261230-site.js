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
          const cmds=["python -B -X utf8 labs/123-assistant-research/track_paragraphs.py --paragraph p01a:r2:c2\npython -B -X utf8 labs/123-assistant-research/track_paragraphs.py --question P01-comparison","python -B -X utf8 labs/123-assistant-research/reader_check_v1.py --output labs/123-assistant-research/results/my-reader-check"]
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

          const ar=main.locator('[data-assistant-mode=selection]'),ledger=main.locator('[data-assistant-mode=states]'),paras=main.locator('.para-coverage')
          const set=async(box,...values)=>{for(const [i,v] of values.entries())await box.locator('select').nth(i).selectOption(v)}
          for(const [name,policy,rows] of d){
            await set(ar,name,policy)
            const range=ar.locator('input[type=range]')
            await range.press('Home')
            for(const [i,row] of rows.entries()){
              if(i)await range.press('ArrowRight')
              const view=await ar.locator('.ar-detail pre').last().evaluate(e=>JSON.parse(e.textContent).record)
              check(view.step===i&&view.question.question_id===name&&same([view.retained.length,view.bytes,view.covered.length],row),[name,policy,i,row])
              const shown=await ar.locator('.ar-metrics dd').allTextContents()
              check(parseInt(shown[0])===row[0]&&parseInt(shown[1])===row[1]&&(view.required.length?parseInt(shown[2])===row[2]:shown[2]==='不适用'),shown)
              record('pack',name,policy,i,...row)
              if(px===17&&i===3&&name==='P01-comparison'&&policy==='adjacent')await capture(ar,'pack')
            }
          }
          for(const [split,table] of Object.entries(s.tables)){
            await set(paras,split)
            if(split==='all'){
              await paras.locator('select').nth(1).selectOption('p01a:r2:c2')
              for(const [i,policy] of ['atomic','adjacent'].entries())for(const use of s.uses[policy]){
                const item=paras.locator('[data-query="'+use.question+'"] [data-found]').nth(i)
                check(await item.getAttribute('data-found')===String(use.present),[policy,use])
                record('use',policy,use.question,use.present)
              }
            }
            for(const field of ['once_anywhere','hits','complete','mean_coverage']){
              await press(paras.locator('[data-unit='+field+']'))
              for(const method of ['atomic','adjacent']){
                const pair=table[method][field],label=Array.isArray(pair)?pair.join(' / '):pair.replace('/',' / ')
                check(await paras.locator('[data-method='+method+']').textContent()===label,[split,field,method,label])
              }
              record('rate',split,field)
              if(px===22&&field==='complete'&&split==='all')await capture(paras,'rate')
            }
          }
          for(const [profile,state,n,job] of s.filters){
            await set(ledger,profile,state)
            const shown=await ledger.locator('.ar-metrics dd').allTextContents()
            const selected=await ledger.locator('select').nth(2).inputValue()
            check(same(shown,['936','4','6'])&&selected===(job??'')&&(await ledger.locator('.ar-filter-count').textContent()).includes('显示 '+n+' 项'),[profile,state,n,selected,shown])
            check(await ledger.locator('select').nth(2).isDisabled()===!n,profile)
            record('filter',profile,state,n,job)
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
