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
          if(id===1004){
            const box=main.locator('.opt-objects')
            for(let mode=0;mode<3;mode++){
              await press(box.locator('.choices button').nth(mode))
              for(const layer of [0,1]){
                await press(box.locator('.controls button').nth(layer))
                for(let projection=0;projection<4;projection++){
                  await press(box.locator('.controls button').nth(2+projection))
                  const counts=(await box.locator('.metrics b').allTextContents()).map(Number)
                  check(counts.join(' ')===['16 16 16','0 8 0','16 8 8'][mode],counts)
                  const sizes=await box.locator('.matrix .size').allTextContents()
                  const owners=await box.locator('.matrix .owner').allTextContents()
                  check(sizes.join('|')==='8 × 64|'+([1,2].includes(projection)?'4':'64')+' × 8',sizes)
                  check(owners.every(x=>x===(mode===1?'未登记':'已登记')),owners)
                  const grad=await box.locator('.grad').allTextContents()
                  const change=await box.locator('.change').allTextContents()
                  const positive=values=>values.map(n=>+(Number(n)>0)).join('')
                  check(positive(grad)===(mode?'01':'11'),grad)
                  check(positive(change)===['11','00','01'][mode],change)
                  record('matrix',mode,layer,'qkvo'[projection],counts,grad,change)
                }
              }
            }
          }
          if(id===1005){
            const box=main.locator('.nf4-costs')
            for(const split of [false,true]){
              await press(box.locator('button').nth(+split))
              for(const row of cases.variants.records){
                await box.locator('select').selectOption(String(row.n))
                const [codes,first,second,plain,double]=split?row.split:row.single
                const numbers=async loc=>(await box.locator(loc).innerText()).match(/\d+/g).map(Number)
                const a=await numbers('.plain'), b=await numbers('.double')
                check(a.join('/')===[codes,4*first,plain].join('/'),a)
                check(b.join('/')===[codes,first,4*second,split?8:4,double].join('/'),b)
                const verdict=await box.locator('.verdict').innerText()
                const expected='双量化'+(plain>double?'节省':'多用')+' '+Math.abs(plain-double)+' 字节'
                check(verdict===expected,[verdict,expected])
                check(await box.locator('.groups > div').count()===(split?2:1),split)
                check(await box.evaluate(e=>e.scrollWidth<=e.clientWidth+1),row.n)
                record('storage',row.n,split,a,b,verdict)
                if(row.n===129&&((split&&px===22)||(!split&&px===17)))await capture(box,split?'split':'single')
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
          check(label.includes(url.includes('shift-reload')?'27 KB':'17.8 MB'),[url,label])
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
