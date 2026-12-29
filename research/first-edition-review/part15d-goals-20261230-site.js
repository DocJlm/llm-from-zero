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
          const box=main.locator('.tool-history')
          const card=main.locator('.card-inputs')
          const select=box.locator('select')
          const dict={allowed:'允许',not_checked:'未检查',rejected:'拒绝',not_started:'未启动',succeeded:'成功',failed:'失败',unknown:'结果未知',
            awaiting_final:'还没有最终答案',execution_unknown:'执行结果未知',budget_exhausted:'预算耗尽',answer_rejected:'答案未通过',needs_human_review:'待人工检查'}
          check(await select.locator('option').count()===35,'options')
          for(const [id,trace] of Object.entries(cases.variants)){
            await select.selectOption(id)
            check(await box.locator('button').count()===trace.events.length,id)
            for(const [j,event] of trace.events.entries()){
              const btn=box.locator('button').nth(j)
              if(j>0)await press(btn)
              check(await btn.getAttribute('aria-pressed')==='true',[id,j])
              const current=await box.evaluate(el=>({
                raw:el.querySelector('pre').textContent,
                title:el.querySelector('.summary').textContent,
                line:el.querySelector('.conclusion').textContent,
                values:Array.from(el.querySelectorAll('.reason,.kv b,.end'),v=>v.textContent),
                ok:Array.from(el.querySelectorAll('button,pre,.result,.identity,.reason,.conclusion,.kv')).every(v=>v.scrollWidth<=v.clientWidth+1)
              }))
              const expected=[event.code,event.call||'未记录',dict[event.admission],dict[event.execution],event.identity||'未分配',
                ...event.before.map((v,i)=>v+' → '+event.after[i]),'整个流程最终状态 · '+dict[trace.status]]
              check(current.ok&&current.raw===event.raw&&current.title===trace.title&&!!current.line,[id,j,width,px,current.ok])
              check(JSON.stringify(current.values)===JSON.stringify(expected),[id,j,current.values,expected])
              if(event.reuse!==null)check(current.line.includes('沿用第 '+event.reuse+' 条'),current.line)
              record(id,j,current.values)
              if(id===(px===17?'T14-run-1':'T24-run-1')&&j===1)await capture(box,'trace'+px)
            }
          }
          const switches=card.locator('.switches [role=group]')
          const summary=card.locator('summary')
          await press(summary)
          for(const i of [0,1])for(const j of [0,1]){
            await press(switches.nth(0).locator('button').nth(i))
            await press(switches.nth(1).locator('button').nth(j))
            const got=await card.evaluate(el=>Array.from(el.querySelectorAll('.record'),(row,n)=>[
              ...Array.from(row.querySelectorAll('.pair span,.outcome small'),v=>v.textContent),
              ...Array.from(el.querySelectorAll('.inspect')[n].querySelectorAll('code'),v=>v.textContent)]))
            const expected=[0,2*i,j,2*i+j].map(n=>{
              const r=cases.scores[n]
              return [r.card_id,r.version,'查卡 '+r.calls+' 次',r.code,r.status]
            })
            check(JSON.stringify(got)===JSON.stringify(expected),[i,j,got,expected])
            record('card',2*i+j,got)
            if(i===1&&j===1)await capture(card,'request'+px)
          }
          await press(summary)
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=[".\\.venv\\Scripts\\python.exe -m pip install -r labs/86-limited-tools/requirements.txt\n.\\.venv\\Scripts\\python.exe -X utf8 -B labs/86-limited-tools/replay.py --out labs/86-limited-tools/results/my-first-run","import copy\nimport json\nfrom replay import Runner, load_inputs\n\nconfig, rows = load_inputs()\noriginal = next(row for row in rows if row[\"scenario_id\"] == \"T01\")\nfor card in (\"C01\", \"C02\"):\n    for version in (\"card-v1\", \"card-v2\"):\n        row = copy.deepcopy(original)\n        row[\"steps\"] = row[\"steps\"][:1]\n        step = row[\"steps\"][0]\n        proposal = json.loads(step[\"raw_proposal\"])\n        proposal[\"arguments\"] = {\"card_id\": card, \"version\": version}\n        step[\"raw_proposal\"] = json.dumps(proposal, separators=(\",\", \":\"))\n\n        runner = Runner(config[\"task.json\"], config[\"cards.json\"],\n                        config[\"parameters.json\"], config[\"answer.schema.json\"],\n                        row, f\"{card}-{version}\")\n        saved = {}\n\n        def save(index, data):\n            saved[index] = data\n            return f\"memory/{index}\"\n\n        result = runner.run(save)\n        event = result[\"events\"][0]\n        print(card, version, event[\"code\"], result[\"counts\"][\"tool_body_calls\"])",".\\.venv\\Scripts\\python.exe -B -X utf8 labs/86-limited-tools/try_cards.py","gradient = 2 * (initial_w - target)\nupdated_w = initial_w - learning_rate * gradient"]
          const blocks=main.locator('div.language-powershell,div.language-python')
          check(await blocks.count()===cmds.length,[id,'commands'])
          for(const [i,expected] of cmds.entries()){
            const block=blocks.nth(i)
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
          check(label.includes('ZIP 6.2 MB'),[url,label])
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
