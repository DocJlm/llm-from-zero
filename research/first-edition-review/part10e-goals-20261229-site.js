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
          const box=main.locator('.retained-scores')
          const selects=box.locator('select')
          const read=async()=>box.evaluate(el=>{
            const values=key=>[...el.querySelectorAll(key)].map(e=>e.innerText)
            const text=key=>values(key)[0]
            return {
              merge:[values('.sources b'),text('.mass'),text('.used'),text('.delta'),text('.formula strong'),values('.validation b'),text('.ce')],
              old:['.count','.better','.worse','.same','.change'].map(text),
              width:el.scrollWidth-el.clientWidth
            }
          })
          if(id===1009){
            for(const card of cases.variants.cards){
              await selects.nth(0).selectOption(String(card.keep))
              await selects.nth(1).selectOption(card.scale)
              for(let i=0;i<9;i++){
                await press(box.locator('.coords button').nth(i))
                const col=card.cols[i]
                const actual=await read()
                const expected=[col.values,col.mass,String(col.n),col.delta,col.weight,[card.target+'/16',card.retained+'/16'],card.ce.toFixed(6)]
                check(JSON.stringify(expected)===JSON.stringify(actual.merge),[expected,actual])
                check(actual.width<=1,[card.key,i,actual.width])
                record('ties',card.key,i,col.weight,col.n)
                if(i===2&&card.scale==='1/2'&&((px===17&&card.keep===3)||(px===22&&card.keep===6)))
                  await capture(box,'k'+card.keep)
              }
            }
          }else{
            for(const trial of cases.variants.probe){
              await selects.nth(0).selectOption(trial.split)
              await selects.nth(2).selectOption(String(trial.stop))
              for(let j=-1;j<trial.docs.length;j++){
                await selects.nth(1).selectOption(String(j))
                const row=j<0?trial:trial.docs[j]
                const actual=await read()
                const expected=[row.count+' 个旧目标',row.better+' 个',row.worse+' 个',row.same+' 个',row.before.toFixed(6)+' → '+row.after.toFixed(6)]
                check(JSON.stringify(expected)===JSON.stringify(actual.old),[trial.split,j,expected,actual.old])
                check(actual.width<=1,[trial.split,j,actual.width])
                record('old',trial.split,trial.stop,j,actual.old)
                if(trial.split==='test'&&trial.stop===2&&((px===17&&j===-1)||(px===22&&j===1)))
                  await capture(box,j===-1?'all':'second')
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
