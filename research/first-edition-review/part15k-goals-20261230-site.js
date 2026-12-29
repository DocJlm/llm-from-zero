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
          const box=main.locator('.control-ledger')
          const diagram=main.locator('.teaching-diagram')
          const svg=diagram.locator('.diagram-scroll svg')
          await svg.waitFor({state:'visible',timeout:18000})
          const label=await svg.textContent()
          check(['保存终止原因','核对返回身份','检查答案结构','另查语义'].every(v=>label.includes(v)),label.slice(0,220))
          const source=diagram.locator('details')
          await press(source.locator('summary'))
          check(await source.evaluate(el=>el.open)&&await source.locator('pre').isVisible(),'diagram source')
          await press(source.locator('summary'))
          record('diagram',await svg.locator('.node').count())
          const select=box.locator('select')
          const back=box.locator('button').first()
          const next=box.locator('button').last()
          check(await select.locator('option').count()===12,'scenarios')
          for(const [sid,row] of Object.entries(cases.scores)){
            await select.selectOption(sid)
            check(await back.isDisabled(),sid)
            for(const [i,step] of row.steps.entries()){
              if(i)await press(next)
              const key=sid+'/'+i
              const actual=await box.evaluate(el=>Array.from(el.querySelectorAll('.cell'),v=>[Number(v.querySelector('b').textContent),Number(v.querySelector('.delta')?.textContent||0)]))
              const end=!row.steps[i+1]?.processed
              const text=await box.textContent()
              check(actual.length===9&&actual.every(([n,d],j)=>n===cases.variants[key][j]&&n-d===(row.steps[i-1]?.counts[j]||0)),[key,actual])
              check((await box.locator('.event').textContent())===step.code&&text.includes(step.tool)&&(!step.call||text.includes(step.call))&&(!step.retry||text.includes(step.retry)),[key,text])
              check((await next.isDisabled())===(i===row.steps.length-1)&&(await back.isDisabled())===(i===0),key)
              check((await box.locator('.outcome').count())===+end&&(!end||text.includes(row.stop)&&text.includes(row.final)),key)
              check((await box.locator('.review').count())===+(end&&row.task!==null),key)
              if(end&&row.task!==null)check(text.includes(row.reason)&&text.includes(row.task?'作者接受':'作者未接受'),key)
              check(await box.evaluate(el=>[el,...el.querySelectorAll('button,.cell,.result,.outcome,select')].every(v=>v.scrollWidth<=v.clientWidth+1)),[key,width,px])
              record('event',key,actual,step.code,end)
              if(key===(px===17?'S13/2':'S67/1'))await capture(box,'event'+px)
            }
            if(row.steps.length>1){
              await press(back)
              check(await box.locator('.event').textContent()===row.steps.at(-2).code,sid)
            }
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["python -m venv .venv-agent\n.\\.venv-agent\\Scripts\\python.exe -m pip install -r labs/93-agent-control/requirements.txt\n.\\.venv-agent\\Scripts\\python.exe -X utf8 -B labs/93-agent-control/test_controller.py --report research/my-lab93-tests.json\n.\\.venv-agent\\Scripts\\python.exe -X utf8 -B labs/93-agent-control/replay.py --output labs/93-agent-control/results/my-run","import json\nfrom pathlib import Path\n\nbase = Path(\"labs/93-agent-control/results/reference-v1\")\nfor scenario in (\"S12\", \"S48\", \"S67\"):\n    path = base / \"runs\" / scenario / \"run.json\"\n    record = json.loads(path.read_text(encoding=\"utf-8\"))\n    counts = record[\"counters\"]\n    print(\n        scenario,\n        counts[\"decisions_started\"],\n        counts[\"tool_attempts_started\"],\n        counts[\"tool_body_calls\"],\n        counts[\"observations_accepted\"],\n        record[\"stop_reason\"],\n        record[\"final_check\"],\n    )",".\\.venv-agent\\Scripts\\python.exe -B -X utf8 follow_record.py","import json\nimport sys\nfrom pathlib import Path\n\nlab = Path(\"labs/93-agent-control\")\nsys.path.insert(0, str(lab.resolve()))\nfrom controller import FixedWorkflow\n\n\ndef load(path):\n    return json.loads(path.read_bytes())\n\n\npolicy = FixedWorkflow(load(lab / \"workflow-policy.json\"))\nruns = lab / \"results/reference-v1/runs\"\npath = runs / \"W02/requests/d02.json\"\n\n\ndef next_args(messages):\n    request = {\"messages\": messages, \"request_id\": \"exercise\"}\n    reply = policy(request)\n    return json.loads(reply[\"raw\"])[\"arguments\"]\n\n\nmessages = load(path)\nprint(\"原样\", next_args(messages))\n\nview = json.loads(messages[1][\"content\"])\nfound = view[\"observations\"][-1][\"return\"][\"result\"]\nfound[\"revision\"] = \"v2\"\nmessages[1][\"content\"] = json.dumps(view)\nprint(\"改版\", next_args(messages))\n\nprint(\"重读\", next_args(load(path)))"]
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
