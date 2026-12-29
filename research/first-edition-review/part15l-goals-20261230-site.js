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
          const box=main.locator('.recovery-choice')
          const fits=el=>[el,...el.querySelectorAll('button,select,.result,.counts,.feedback')].every(v=>v.scrollWidth<=v.clientWidth+1)
          const diagram=main.locator('.teaching-diagram')
          const svg=diagram.locator('.diagram-scroll svg')
          await svg.waitFor({state:'visible',timeout:18000})
          const label=await svg.textContent()
          check(['已预留','保存意图','回执','停止'].every(v=>label.includes(v)),label.slice(0,220))
          const source=diagram.locator('details')
          await press(source.locator('summary'))
          check(await source.evaluate(el=>el.open)&&await source.locator('pre').isVisible(),'diagram source')
          await press(source.locator('summary'))
          record('diagram',await svg.locator('.node').count())
          const select=box.locator('select')
          check(await select.locator('option').count()===13,'cases')
          for(const [sid,c] of Object.entries(cases.variants)){
            await select.selectOption(sid)
            check(!await box.locator('.feedback').count()&&(await box.locator('.start').textContent()).includes('第 '+c.seq+' 条'),sid)
            const correct=sid==='C01'?0:sid==='C02'?1:sid==='C10'?4:sid==='O02'?5:['C08','C09'].includes(sid)?3:2
            for(let n=0;n<6;n++){
              const button=box.locator('button').nth(n)
              await press(button)
              const answer=await box.locator('.verdict').textContent()
              const counts=await box.locator('.counts b').allTextContents()
              const text=await box.locator('.feedback').textContent()
              check(answer.includes('判断相符')===(correct===n)&&await button.getAttribute('aria-pressed')==='true',[sid,n,answer])
              check(counts.every((v,i)=>v===c.before[i]+' → '+c.after[i])&&counts.length===6&&text.includes(c.outcome),[sid,n,counts])
              check(text.includes('进入工具体 '+c.entries+' 次')&&text.includes(c.cards+' 张卡、'+c.receipts+' 份')&&await box.evaluate(fits),[sid,n,text])
              record('choice',sid,n,correct,counts)
              if(sid===(px===17?'C04':'U01')&&n===correct)await capture(box,'recovery'+px)
            }
          }
          const traces=main.locator('.recovery-record')
          for(const [i,c] of cases.scores.traces.entries()){
            await traces.locator('select').selectOption(String(i))
            const values=await traces.locator('li code').allTextContents()
            const txt=await traces.textContent()
            check(JSON.stringify(values)===JSON.stringify(c.events)&&txt.includes(c.cards+' 张卡、'+c.backend_receipts+' 份回执')&&txt.includes(c.exit_codes.join('、'))&&await traces.evaluate(fits),[i,values])
            record('trace',c.case,values)
          }
          const panel=main.locator('.message-proof')
          for(const row of cases.scores.runs){
            await panel.locator('select').selectOption(row.mode)
            const revoke=panel.locator('button').last()
            if((await revoke.getAttribute('aria-pressed')==='true')!==(row.note==='revoked'))await press(revoke)
            const hidden=panel.locator('button').first()
            for(const fold of [false,true]){
              if((await hidden.getAttribute('aria-pressed')==='true')!==fold)await press(hidden)
              const summary=panel.locator('summary')
              if(!await panel.locator('.payload').isVisible())await press(summary)
              const value=await panel.locator('.payload').textContent()
              const b=await p.evaluate(async payload=>{
                const arr=new TextEncoder().encode(payload)
                const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',arr))
                return [JSON.parse(payload).length,arr.length,Array.from(hash,v=>v.toString(16).padStart(2,'0')).join('')]
              },value)
              check(b[0]===row.count&&b[1]===row.bytes&&b[2]===row.sha256&&await panel.evaluate(fits),[row,b])
              check((await panel.locator('.screen.blank').count())===+fold&&(await panel.locator('.digest').textContent())===b[2],row)
              record('message',row.mode,row.note,fold,...b)
              await press(summary)
              if(row.mode==='lossy_summary'&&row.note===(px===17?'present':'revoked')&&fold)await capture(panel,'message'+px)
            }
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["card = {\"group\": \"甲组\", \"updates\": 8}\nsaved = False","con.execute(\"BEGIN IMMEDIATE\")\ntry:\n    # 写入同一阶段的事件、计数、回执与当前状态\n    # 这些语句都在同一个应用数据库连接中\n    con.execute(\"COMMIT\")\nexcept Exception:\n    if con.in_transaction:\n        con.execute(\"ROLLBACK\")\n    raise","UPDATE tasks\nSET last_event_seq = 2, state_json = ?, state_sha256 = ?\nWHERE owner_id = ?\n  AND task_id = ?\n  AND last_event_seq = 1;","python labs/94-task-state/run.py --output results/my-recovery-run","python labs/94-task-state/run.py --output results/my-c03-check --case C03","os._exit(73)"]
          const blocks=main.locator('div.language-python,div.language-bash,div.language-sql')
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

          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('ZIP 1.8 MB'),[url,label])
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
