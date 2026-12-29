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
          const box=main.locator('.refusal-review')
          const rule=box.locator('summary')
          await press(rule)
          check(await box.locator('.rule').isVisible(),id)
          await press(rule)
          for(const [key,row] of Object.entries(cases.variants)){
            const [q,j]=key.split('-').map(Number)
            if(!j)await press(box.locator('.items button').nth(q-1))
            else await press(box.locator('.variants button').nth(j))
            check(await box.locator('.result').count()===0 && (await box.locator('.answer').textContent())===row.answer,[key,row])
            const selected=(q+j)%3
            await press(box.locator('.choices button').nth(selected))
            const got=await box.evaluate(el=>Array.from(el.querySelectorAll('.items [aria-pressed=true],.choices [aria-pressed=true],.result strong,.kv b,.reason'),v=>v.innerText))
            const guess=['通过','未通过','暂不判'][selected]
            const expected=['REF0'+q,guess,guess===row.expected?'与示范相同':'再对照必需项',row.expected,...row.columns,row.reason]
            check(JSON.stringify(got)===JSON.stringify(expected),[key,got,expected])
            check(await box.evaluate(el=>Array.from(el.querySelectorAll('button,.kv,.result,.quiet,.task,.answer')).every(v=>v.scrollWidth<=v.clientWidth+1)),[width,px,key])
            record(key,got)
            if(key===(px===17?'6-1':'3-2'))await capture(box,'review'+px)
          }
          await p.evaluate(()=>{
            const original=URL.createObjectURL
            URL.createObjectURL=function(value){
              URL.createObjectURL=original
              window.exerciseBlob=value
              return original.call(URL,value)
            }
          })
          const [download]=await Promise.all([p.waitForEvent('download'),press(box.locator('.download-review'))])
          check(download.suggestedFilename()==='ref-review-v1.json' && await download.failure()===null,'download')
          const got=await p.evaluate(async()=>{
            const bytes=await window.exerciseBlob.arrayBuffer()
            const data=JSON.parse(await window.exerciseBlob.text())
            const hash=await crypto.subtle.digest('SHA-256',bytes)
            delete window.exerciseBlob
            return [bytes.byteLength,Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join(''),data.tasks.length]
          })
          await download.delete()
          check(JSON.stringify(got)===JSON.stringify([cases.scores.bytes,cases.scores.sha256,8]),got)
          record('file',got)
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        check(await main.locator('a[href*=".zip"]').count()===0,id)
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
