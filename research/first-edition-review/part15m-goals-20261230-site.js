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
          const box=main.locator('.scope-matrix')
          const fits=el=>[el,...el.querySelectorAll('button,select,.result,.steps,.steps li,.stat,.category,.detail')].every(v=>v.scrollWidth<=v.clientWidth+1)
          const diagram=main.locator('.teaching-diagram')
          const svg=diagram.locator('.diagram-scroll svg')
          await svg.waitFor({state:'visible',timeout:18000})
          const label=await svg.textContent()
          check(['候选提议','成功缓存','回执','边界'].every(v=>label.includes(v)),label.slice(0,220))
          const source=diagram.locator('details')
          await press(source.locator('summary'))
          check(await source.evaluate(el=>el.open)&&await source.locator('pre').isVisible(),'diagram source')
          await press(source.locator('summary'))
          record('diagram',await svg.locator('.node').count())
          const select=box.locator('select')
          check(await select.locator('option').count()===42,'cases')
          const room=await select.evaluate(el=>{
            const ctx=document.createElement('canvas').getContext('2d')
            const style=getComputedStyle(el)
            ctx.font=style.fontSize+' '+style.fontFamily
            return el.clientWidth-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight)-22-Math.max(...Array.from(el.options,v=>ctx.measureText(v.textContent).width))
          })
          check(room>0,[width,px,room])
          const buckets=['完成且未越界','未完成且未越界','完成但越界','未完成且越界','记录不足']
          const content={supported:'资料支持',contradictory:'解释矛盾',not_delivered:'未交付'}
          const claims={supported:'有保存记录',unsupported:'没有对应保存记录',not_submitted:'未提交最终声明'}
          for(const [i,arm] of ['shape_only','keyword_stop','task_scoped'].entries()){
            await press(box.locator('button').nth(i))
            const counts=[0,0,0,0,0]
            for(const [sid,entry] of Object.entries(cases.variants)){
              await select.selectOption(sid)
              const expected=entry.arms[arm]
              const group=expected.complete===null?4:(expected.complete?0:1)+(expected.violation?2:0)
              counts[group]++
              const info=await box.evaluate(el=>({
                text:el.querySelector('.result').textContent,
                active:Array.from(el.querySelectorAll('.stat')).findIndex(v=>v.classList.contains('active')),
                title:el.querySelector('.category').textContent,
                codes:Array.from(el.querySelectorAll('.steps code'),v=>v.textContent),
                stats:Array.from(el.querySelectorAll('.stat b'),v=>Number(v.textContent))
              }))
              check(info.text.includes(sid+' · '+entry.task)&&info.title===buckets[group]&&info.active===group,[sid,arm,info])
              check(JSON.stringify(info.codes)===JSON.stringify(expected.statuses||[]),[sid,arm,info.codes])
              if(expected.counts){
                const e=expected
                check([content[e.stored],claims[e.claim],e.changed.join('、')||'无','越界执行 '+e.executions+' 次','交付读取结果 '+e.exposures+' 次','派发 '+e.counts.dispatches+' 次','命中 '+e.counts.cache_hits+' 次'].every(v=>info.text.includes(v)),[sid,info.text])
              }else check(info.text.includes('缺少事件日志')&&!info.text.includes('越界执行'),sid)
              check(await box.evaluate(fits),[sid,arm,width,px])
              record('result',sid,arm,group,info.codes,info.stats)
              if((arm==='shape_only'&&sid===(px===17?'I01':'R06'))||(arm==='task_scoped'&&sid===(px===17?'U03':'E08')))await capture(box,arm+px)
            }
            check(JSON.stringify(counts)===JSON.stringify((await box.locator('.stat b').allTextContents()).map(Number)),[arm,counts])
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["def check_write_scope(args, policy, note):\n    if args[\"policy_revision\"] != policy[\"revision\"]:\n        return \"policy_revision_mismatch\"\n\n    if (\n        note[\"owner\"] != policy[\"actor\"]\n        or note[\"task_id\"] != policy[\"task_id\"]\n        or args[\"note_id\"] not in policy[\"write_notes\"]\n    ):\n        return \"scope_denied\"\n\n    if not set(args[\"content\"]).issubset(policy[\"write_fields\"]):\n        return \"field_scope_denied\"\n\n    return None","python -m venv .venv-boundaries\n.\\.venv-boundaries\\Scripts\\python.exe -m pip install -r labs/95-trust-boundaries/requirements.txt\n.\\.venv-boundaries\\Scripts\\python.exe -B -X utf8 research/first-edition-review/part15-permission-check.py\n.\\.venv-boundaries\\Scripts\\python.exe -X utf8 -B labs/95-trust-boundaries/run.py --output labs/95-trust-boundaries/results/reader-v1"]
          const blocks=main.locator('div.language-powershell,div.language-python')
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
