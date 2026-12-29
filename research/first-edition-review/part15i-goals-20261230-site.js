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
          const box=main.locator('.grounded-trace')
          const hand=main.locator('.study.paths')
          const fits=el=>[el,...el.querySelectorAll('button,select,.result,.passage,.kv,.prob,.verbatim,.gate')].every(v=>v.scrollWidth<=v.clientWidth+1)
          for(const [k,expected] of Object.entries(cases.variants)){
            const [t,s]=k.split('/').map(Number)
            await press(hand.locator('button').nth([2,4,5,6,8].indexOf(t)))
            const cb=hand.getByRole('checkbox')
            if(await cb.isChecked()!==!!s){
              if(touch)await press(cb)
              else await cb.press('Space')
            }
            const got=await hand.evaluate(el=>Object.fromEntries(Array.from(el.querySelectorAll('[data-value]'),e=>[e.dataset.value,Number(e.textContent)])))
            check(Object.keys(got).length===7&&Object.entries(expected).every(([key,v])=>v===got[key])&&await hand.evaluate(fits),[k,got,expected])
            record('probability',k,got)
            if(k===(px===17?'6/0':'6/1'))await capture(hand,'prior'+px)
          }
          const select=box.locator('select')
          check(await select.locator('option').count()===16,'options')
          for(const [fid,row] of Object.entries(cases.scores)){
            await select.selectOption(fid)
            check(await box.locator('.review').count()===0,'review reset '+fid)
            const txt=await box.textContent()
            check([row.query,row.request,row.tokens+' / '+row.limit,row.status,...row.response.claims.map(a=>a.text),...row.response.limitations].every(s=>txt.includes(s)),[fid,txt])
            const original=await box.locator('.verbatim').allTextContents()
            const marked=await box.locator('mark').allTextContents()
            check(JSON.stringify(original)===JSON.stringify(row.evidence.map(e=>e.text))&&JSON.stringify(marked)===JSON.stringify(row.citations.map(e=>e.quote)),[fid,original,marked])
            for(const c of row.citations)check(txt.includes('['+c.codepoints.join(', ')+')')&&txt.includes('['+c.utf8_text_bytes.join(', ')+')'),fid)
            if(row.review){
              const open=box.locator('button')
              await press(open)
              const verdict=await box.locator('.review').textContent()
              check(verdict.includes(row.review.task.reason)&&row.review.claims.every(a=>verdict.includes(a.reason)&&verdict.includes('包内资料'+(a.provided_context_support?'':'不')+'支持 · 所引原话'+(a.cited_evidence_support?'':'不')+'支持')),[fid,verdict])
              if(fid==='F01'){
                await press(open)
                check(await box.locator('.review').count()===0,'close')
              }
            }else check(await box.locator('button').count()===0,fid)
            check(await box.evaluate(fits),fid)
            record('answer',fid,row.status,marked,row.review?.claims.length??null)
            if(fid===(px===17?'F03':'F29'))await capture(box,'quote'+px)
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["text[start:end] == quote\ntext.encode(\"utf-8\")[byte_start:byte_end].decode(\"utf-8\") == quote","from datetime import datetime, timezone\n\nrecords = {\n    \"E01\": \"L17 a 开始 2025-03-15T23:58+08:00\",\n    \"E02\": \"L17 b 结束 2025-03-16T01:11+09:00\",\n    \"E03\": \"L17 a 结束 2025-03-16T01:06+09:00\",\n}\n\n\ndef compare(first, last):\n    a = first.split()\n    b = last.split()\n    if a[:2] != b[:2]:\n        return \"任务或尝试不同\"\n    if a[2] != \"开始\" or b[2] != \"结束\":\n        return \"动作不配对\"\n\n    start = datetime.fromisoformat(a[3])\n    end = datetime.fromisoformat(b[3])\n    if start.utcoffset() is None or end.utcoffset() is None:\n        return \"缺少时间偏移\"\n\n    start = start.astimezone(timezone.utc)\n    end = end.astimezone(timezone.utc)\n    seconds = (end - start).total_seconds()\n    if seconds < 0:\n        return \"结束早于开始\"\n    return f\"{seconds / 60:g} 分钟\"\n\n\nfor key in (\"E02\", \"E03\"):\n    print(key, compare(records[\"E01\"], records[key]))\n\nno_offset = \"L17 a 结束 2025-03-16T01:06\"\nprint(\"删掉偏移\", compare(records[\"E01\"], no_offset))","python -m venv .venv-rag\n.\\.venv-rag\\Scripts\\python.exe -m pip install --require-hashes -r labs/91-grounded-answers/requirements-win-cpu.lock.txt\n.\\.venv-rag\\Scripts\\python.exe -X utf8 -B labs/91-grounded-answers/prepare_tokenizer.py",".\\.venv-rag\\Scripts\\python.exe -X utf8 -B labs/91-grounded-answers/test_answers.py --report research/my-lab91-tests.json\n.\\.venv-rag\\Scripts\\python.exe -X utf8 -B labs/91-grounded-answers/replay.py --output labs/91-grounded-answers/results/my-run"]
          const blocks=main.locator('div.language-powershell,div.language-python')
          check(await blocks.count()===cmds.length,[id,'commands'])
          for(const [i,expected] of cmds.entries()){
            const block=blocks.nth(i)
            if(!await block.isVisible()){
              const outer=block.locator('xpath=ancestor::details[1]')
              await press(outer.locator('summary').first())
            }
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
