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
          const box=main.locator('.attempt-inspector')
          const fits=el=>[el,...el.querySelectorAll('button,select,.result,.layer,.digest,.identity,.pair,.quote,.code,.sources')].every(v=>v.scrollWidth<=v.clientWidth+1)
          const diagram=main.locator('.teaching-diagram')
          const svg=diagram.locator('.diagram-scroll svg')
          await svg.waitFor({state:'visible',timeout:18000})
          const label=await svg.textContent()
          check(['一次尝试','原文摘录','读者发起保存','操作回执'].every(v=>label.includes(v)),label.slice(0,220))
          const source=diagram.locator('details')
          await press(source.locator('summary'))
          check(await source.evaluate(el=>el.open)&&await source.locator('pre').isVisible(),'diagram source')
          await press(source.locator('summary'))
          record('diagram',await svg.locator('.node').count())
          const select=box.locator('select')
          check(await select.locator('option').count()===13,'sample count')
          const status={not_run:'未执行',passed:'通过',rejected:'拒绝'}
          for(const [key,row] of Object.entries(cases.variants)){
            await select.selectOption(key)
            const layer=await box.locator('.layer b').allTextContents()
            check(layer.length===6&&row.layers.every((v,i)=>layer[i]===status[v[1]]),[key,layer])
            const identity=await box.locator('.identity').textContent()
            check(identity.includes(String(row.size)+' 字节')&&identity.includes(key==='recompute'?'重新摘录':key),identity)
            const verdict=await box.locator('.result').textContent()
            check(row.draft?verdict.includes('有草稿，未保存为笔记'):verdict.includes(row.stop)&&verdict.includes('没有草稿'),verdict)
            const summary=box.locator('summary')
            await press(summary)
            check(await box.locator('.digest').textContent()===row.sha256&&await box.locator('.sources').textContent()===row.sources.join('、')&&await box.evaluate(fits),key)
            const selected=key===(px===17?'receipt-duplicate-key':'receipt-bad-quote')
            if(selected)await capture(box,'details'+px)
            await press(summary)
            if(key in cases.scores){
              const [claim,quote]=cases.scores[key]
              check((await box.locator('.chosen').textContent()).includes(claim)&&(await box.locator('.quote').textContent()).includes(quote),key)
              const reveal=box.locator('.reason')
              await press(reveal)
              check((await box.locator('.explanation').textContent()).includes('重复保存')&&await box.evaluate(fits),key)
              if(key===(px===17?'receipt-supported':'receipt-contradicted'))await capture(box,'pair'+px)
              await press(reveal)
            }else check(!await box.locator('.reason').count(),key)
            record('sample',key,layer,row.sha256,row.draft)
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["python -m venv .reader-env\n.\\.reader-env\\Scripts\\python.exe -m pip install .\\llm_study_assistant-0.1.0.dev1-py3-none-any.whl\n$study = '.\\.reader-env\\Scripts\\llm-study.exe'\n& $study doctor --workspace .\\my-study --json\n& $study init --workspace .\\my-study\n& $study task create --workspace .\\my-study --task-id delivery-reading --title '交付章节阅读'\n& $study ask --workspace .\\my-study --task delivery-reading --query '为什么保存提示丢失时先查询原来的操作ID？'\n& $study serve --workspace .\\my-study",".\\.reader-env\\Scripts\\llm-study.exe history --workspace .\\my-study --task delivery-reading --json\n.\\.reader-env\\Scripts\\llm-study.exe notes --workspace .\\my-study --json",".\\.reader-env\\Scripts\\python.exe -X utf8 -c \"print('学' * 159 + '🙂')\"","python -m venv .build-env\n.\\.build-env\\Scripts\\python.exe -m pip install build==1.6.1\n.\\.build-env\\Scripts\\python.exe -X utf8 scripts\\build_release.py --out results\\my-build","document_text[start:end] == evidence_text","from pathlib import Path\nfrom tempfile import TemporaryDirectory\nfrom llm_study_assistant.jsonio import AppError, obj\nfrom llm_study_assistant.runtime import Runtime\n\nwith TemporaryDirectory() as folder:\n    with Runtime(Path(folder) / \"study\", initialize=True) as app:\n        app.create_task(obj(\"task_create\", operation_id=\"create\",\n                            task_id=\"lesson\", title=\"两次保存\"))\n        answer = app.ask_wait(obj(\n            \"ask\", request_id=\"ask-one\", task_id=\"lesson\",\n            query=\"保存回执丢失后怎么办？\", collections=[\"course\"],\n            top_k=3, mode=\"extract\"))\n        first = obj(\"save_note\", task_id=\"lesson\", note_id=\"n1\",\n                    draft_id=answer[\"draft\"][\"draft_id\"], title=\"回执\",\n                    operation_id=\"start\", annotation=\"初稿\", expected_revision=0)\n        app.save_note(first)\n\n        a = dict(first, operation_id=\"save-a\", expected_revision=1,\n                 annotation=\"先查原回执\")\n        b = dict(a, operation_id=\"save-b\", annotation=\"补记修订号\")\n        for req in (a, a, dict(a, annotation=\"补记修订号\"), b):\n            try:\n                receipt = app.save_note(req)\n                print(req[\"operation_id\"], receipt[\"result_revision\"])\n            except AppError as err:\n                print(req[\"operation_id\"], err.code)\n\n        current = app.read_note(\"n1\")[\"note\"]\n        print(current[\"revision\"], current[\"annotation\"])","[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)\n$study = '.\\.reader-env\\Scripts\\llm-study.exe'\n$askLines = & $study ask --workspace .\\my-study --task delivery-reading --query '没有记录为什么不能填零？' --request-id delivery-cli-question --json\nif ($LASTEXITCODE -ne 0) { throw '提问未完成，请保留错误记录。' }\n$attemptView = ($askLines -join \"`n\") | ConvertFrom-Json\nif ($null -eq $attemptView.draft) { throw '没有可保存草稿。' }\n$saveInput = [ordered]@{\n    schema_version = 'lab96.v1'\n    kind = 'save_note'\n    operation_id = 'delivery-cli-save'\n    task_id = 'delivery-reading'\n    draft_id = $attemptView.draft.draft_id\n    note_id = 'delivery-cli-note'\n    expected_revision = 0\n    title = '未知与零的区别'\n    annotation = '这里保存课程原文摘录，另记我自己的阅读疑问。'\n}\n$saveJson = $saveInput | ConvertTo-Json -Depth 10\n[IO.File]::WriteAllText((Join-Path (Get-Location) 'save-note.json'), $saveJson, [Text.UTF8Encoding]::new($false))\n& $study note save --workspace .\\my-study --input .\\save-note.json --json\nif ($LASTEXITCODE -ne 0) { throw '先查原保存操作，不要自动换ID。' }\n& $study operation --workspace .\\my-study --id delivery-cli-save --json\n& $study note show --workspace .\\my-study --note delivery-cli-note --json","[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)\n$study = '.\\.reader-env\\Scripts\\llm-study.exe'\n& $study task create --workspace .\\my-study --task-id reader-exercise --title '我的交付练习'\n$okLines = & $study ask --workspace .\\my-study --task reader-exercise --query '资料改版以后，旧笔记能不能直接当作当前资料的结论？' --request-id reader-fresh-question --json\nif ($LASTEXITCODE -ne 0) { throw '先检查本次提问错误。' }\n$okView = ($okLines -join \"`n\") | ConvertFrom-Json\n$okView.attempt.attempt_id\n$okView.packet.evidence | Select-Object evidence_id, revision, start, end, text","$badLines = & $study replay --workspace .\\my-study --task reader-exercise --fixture receipt-duplicate-key --request-id reader-duplicate-key --json\n$badExit = $LASTEXITCODE\n$badView = ($badLines -join \"`n\") | ConvertFrom-Json\n$badExit\n$badView.attempt | Select-Object attempt_id, status, stop_reason, transport_state\n$badView.check.layers | Format-Table layer, status, code\n$badView.artifacts | Select-Object artifact_id, role, complete, byte_count, sha256\n& $study show --workspace .\\my-study --attempt $badView.attempt.attempt_id --json"]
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
