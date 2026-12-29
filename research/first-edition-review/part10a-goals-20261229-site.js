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
          if(id===1002){
            const labels=main.locator('.chat-labels')
            const slider=labels.locator('input[type=range]')
            for(const erase of [false,true]){
              const toggle=labels.locator('input[type=checkbox]')
              if(await toggle.isChecked()!==erase)await toggle.press('Space')
              await slider.press('Home')
              for(let n=1;n<=13;n++){
                if(n>1)await slider.press('ArrowRight')
                const actual=await labels.locator('li.scored').evaluateAll(nodes=>nodes.map(el=>Number(el.querySelector('small').innerText.split(' ')[1])))
                const expected=[5,6,11,12].filter(i=>i<n&&(!erase||i%2===1))
                check(JSON.stringify(actual)===JSON.stringify(expected),[erase,n,actual])
                record('cut',erase,n,actual)
              }
            }
            const pair=main.locator('.boundary')
            for(let i=0;i<7;i++){
              await press(pair.locator('.options button').nth(i))
              const stable=await pair.locator('.result strong').innerText()
              const used=await pair.locator('.piece.used').count()
              check(stable===([1,3,4,5].includes(i)?'前缀编号相同':'前缀编号变了'),[i,stable])
              check(used===([0,2].includes(i)?0:1),[i,used])
              record('split',i,stable,used)
            }
            const tape=main.locator('.answer-tape')
            for(const later of [false,true]){
              await press(tape.locator('.options button').nth(+later))
              for(const thinking of [false,true]){
                await press(tape.locator('.options button').nth(2+Number(thinking)))
                for(const erase of [false,true]){
                  const control=tape.locator('input[type=checkbox]')
                  if(await control.isChecked()!==erase)await control.press('Space')
                  const values=await tape.locator('.readout b').allTextContents()
                  const target=Number(values[1])
                  check(target===(later?3:thinking?6:10)-Number(erase),values)
                  check(Number(values[0])===(thinking?23:27),values)
                  record('span',later,thinking,erase,target)
                }
              }
            }
          }
          if(id===1003){
            const box=main.locator('.sft-answers')
            const pick=box.locator('select')
            for(const [group,part,n,scores] of cases.scores){
              await pick.nth(0).selectOption(group)
              await pick.nth(1).selectOption(part)
              const actual=await box.locator('.score b').allTextContents()
              check(scores.join(',')===actual.join(','),[actual,scores])
              const title=await box.locator('.scores strong').innerText()
              const rows=cases.variants.answers.filter(r=>group==='all'||(group==='missing')===Boolean(r.missing))
              check(title===rows.length+' 个回答，共 '+n+' 个目标',title)
              record('scores',group,part,n,actual)
              if(part==='content'){
                for(let i=0;i<rows.length;i++){
                  await pick.nth(2).selectOption(String(i))
                  const row=rows[i]
                  const actual=await box.locator('.output b').allTextContents()
                  check(actual.every((v,k)=>v===(row.models[k].text||'〈空〉'))&&actual.length===3,[i,actual])
                  const ids=await box.locator('.ids').innerText()
                  check(ids==='目标编号 '+row.targets.join(' · '),ids)
                  const text=await box.locator('.answer').innerText()
                  check(text.includes(row.question)&&text.includes('「'+row.reference+'」'),text)
                  check(text.includes(row.missing?'词表缺少「'+row.missing+'」':'词表能写全这个答案'),text)
                  check(await box.evaluate(e=>e.scrollWidth-e.clientWidth)<=1,[i,group])
                  if(group==='all'&&px===17&&i===0)await capture(box,'first')
                  if(group==='known'&&px===22&&i===1)await capture(box,'known')
                  record('answer',group,i,row.question,actual)
                }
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
