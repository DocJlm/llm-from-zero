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
          const box=main.locator('.vector-evidence')
          const previous=main.locator('.batch')
          const select=box.locator('select')
          const checkbox=box.getByRole('checkbox')
          const fits=el=>Array.from(el.querySelectorAll('.kv,article,.input,.tools,.question,.result,.values,button')).every(v=>v.clientWidth+1>=v.scrollWidth)
          await press(box.locator('summary'))
          for(const [qid,q] of Object.entries(cases.scores.questions)){
            await select.selectOption(qid)
            check(await box.locator('.query').innerText()===q.query,qid)
            check(!(await checkbox.isChecked()),qid)
            for(const [i,[mode,row]] of Object.entries(q.choices).entries()){
              if(i)await press(box.locator('button').nth(i))
              for(const flag of [false,true]){
                if(await checkbox.isChecked()!==flag){
                  if(touch)await press(checkbox)
                  else await checkbox.press('Space')
                }
                const got=await box.evaluate(el=>Array.from(el.querySelectorAll('article'),v=>[
                  v.querySelector('b').textContent,v.querySelector('.number').textContent,v.querySelector('.text').textContent,
                  v.querySelector('.move')?.textContent||'',v.querySelector('strong')?.textContent||'']))
                const expected=row.hits.map(([id,score,supports],rank)=>{
                  const base=q.choices.learner.hits.findIndex(r=>r[0]===id)
                  const move=mode==='learner'?'':base<0?'新进前四':base===rank?'名次不变':base>rank?'上升 '+(base-rank)+' 位':'下降 '+(rank-base)+' 位'
                  return [(rank+1)+' · '+id,score.toFixed(6),cases.scores.docs[id],move,flag?(supports?'标为支持':'未标为支持'):'']
                })
                check(JSON.stringify(got)===JSON.stringify(expected),[qid,i,flag,got])
                const source=await box.locator('.input,.length').allTextContents()
                check(source[0]===row.input&&source[1]==='编码后保留 '+row.tokens+' 个词元',source)
                check(await box.evaluate(fits),[qid,mode,flag])
                record(qid,mode,flag,got.map(r=>[r[0],r[1],r[3],r[4]]))
                if(flag&&qid===(px===17?'Q04':'Q08')&&mode===(px===17?'mean':'learner'))await capture(box,'rank'+px)
              }
            }
          }
          await press(box.locator('summary'))
          const pct=x=>(100*x).toFixed(1)+'%'
          for(const [key,r] of Object.entries(cases.variants)){
            const [n,both,t]=key.split('/').map(Number)
            for(const [i,j] of [[1,2,4].indexOf(n),both,t===1?0:1].entries()){
              const btn=previous.locator('.choice').nth(i).locator('button').nth(j)
              if(await btn.getAttribute('aria-pressed')!=='true')await press(btn)
            }
            const shown=await previous.locator('.values span,.totals b').allTextContents()
            const expected=r.gradient.flatMap((g,i)=>[
              (r.positive.includes(i)?'正例':'负例')+' · '+pct(r.shares[i]),
              '梯度 '+(g>0?'+':'')+g.toFixed(4)+' · '+(g>0?'压低':g<0?'推高':'不变')
            ])
            expected.push(pct(r.mass),r.loss.toFixed(4))
            check(JSON.stringify(shown)===JSON.stringify(expected),[key,shown,expected])
            check(await previous.evaluate(fits),key)
            record('batch',key,shown)
            if(key===(px===17?'4/1/1':'2/0/0.5'))await capture(previous,'batch'+px)
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["token_states = model_output.last_hidden_state\nraw_vectors = token_states[:, 0, :]","python --version\npython -m venv .venv-dense\n.\\.venv-dense\\Scripts\\python.exe -X utf8 -B labs/89-retrieval-vectors/prepare_model.py\n.\\.venv-dense\\Scripts\\python.exe -m pip install --require-hashes --only-binary=:all: -r labs/89-retrieval-vectors/requirements-win-cpu.lock.txt\n.\\.venv-dense\\Scripts\\python.exe -X utf8 -B -m unittest discover -s labs/89-retrieval-vectors -p test_retrieval.py -v\n.\\.venv-dense\\Scripts\\python.exe -X utf8 -B labs/89-retrieval-vectors/retrieval.py --out labs/89-retrieval-vectors/results/my-first-run","import json\nfrom pathlib import Path\n\nbase = Path(\"labs/89-retrieval-vectors/results/reference-v1\")\nresponse = json.loads((base / \"toy/learner-Q01.json\").read_text(encoding=\"utf-8\"))\nfirst = response[\"ranking\"][0]\nrecord_path = base / \"encodings\" / (first[\"encoding_id\"] + \".json\")\nrecord = json.loads(record_path.read_text(encoding=\"utf-8\"))\nprint(first[\"doc_id\"])\nprint(record[\"trace\"][\"encoder_input\"])\nprint(len(record[\"raw_vector\"]), len(record[\"unit_vector\"]))"]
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
