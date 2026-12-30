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
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["python -B -X utf8 labs/114-multimodal-evidence/check_transcript.py --clip B5 --quote \"6除以9\"\npython -B -X utf8 labs/114-multimodal-evidence/check_transcript.py --clip B6 --quote \"6改為七\"","python -m venv .venv-evidence\n.\\.venv-evidence\\Scripts\\python.exe -m pip install --index-url https://pypi.org/simple -c .\\constraints.txt .\\llm_study_assistant-0.1.0.dev1-py3-none-any.whl .\\llm_evidence_assistant-0.1.0.dev2-py3-none-any.whl\n.\\.venv-evidence\\Scripts\\python.exe -m pip check\n.\\.venv-evidence\\Scripts\\llm-evidence.exe doctor\n.\\.venv-evidence\\Scripts\\llm-evidence.exe serve --workspace .\\my-study --initialize --connection-file .\\session-001.json",".\\.venv-evidence\\Scripts\\llm-evidence.exe serve --workspace .\\my-study --connection-file .\\session-002.json","python -X utf8 labs/114-multimodal-evidence/version_walkthrough_v2.py --python \"你的安装环境/Scripts/python.exe\" --output labs/114-multimodal-evidence/results/my-version-walkthrough"]
          const blocks=main.locator('div.language-powershell')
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


          const d=cases.variants,s=cases.scores
          const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
          const section=k=>main.locator('.en-lab[data-mode="'+k+'"]')
          const choose=(box,i,v)=>box.locator('select').nth(i).selectOption(String(v))
          const set=async(box,vals)=>{for(const [i,v] of vals.entries())await box.locator('input').nth(i).fill(String(v))}
          const read=async box=>{
            const r=JSON.parse(await box.locator('.raw pre').textContent())
            check(same(r.sources,d.sources),r.mode)
            return r.result
          }
          for(const k of ['geometry','clock','citation','version','receipt','denominator'])await press(section(k).locator('footer button'))
          const geo=section('geometry')
          for(const [i,row] of d.geometry.entries()){
            const q=row.input
            await choose(geo,0,q.units)
            await set(geo,[q.left,q.top,q.right,q.bottom])
            const r=await read(geo)
            check(row.error?r.error===row.error:r.ok&&same(r.pixel_cover,row.result.source_pixel_cover)&&same(r.source_fractions,row.result.source_box_fraction),[i,r])
            record('geometry',i,r.ok,r.error||r.pixel_cover)
          }
          const clock=section('clock')
          for(const [i,row] of d.clock.entries()){
            await set(clock,[row.input.start,row.input.end])
            const r=await read(clock)
            check(row.error?r.error===row.error:r.ok&&same(r.source_frames,row.result.source_sample_frames)&&same(r.view_frames,row.result.view_sample_frames),[i,r])
            record('clock',i,r.ok,r.error||r.source_frames)
          }
          const cite=section('citation')
          for(const [key,support] of Object.entries({correct:'supported',wrong_column:'unsupported',duplicate:'unsupported',missing_slot:'not_evaluated',no_context:'unknown'})){
            await choose(cite,0,key)
            const hidden=await read(cite)
            check(hidden.semantic===undefined,hidden)
            await press(cite.getByRole('button',{name:'查看作者判读'}))
            const r=await read(cite)
            check(r.semantic===support&&r.independent_sources===1&&r.mechanical===(key==='missing_slot'?'unknown_or_dropped_slot':'passed'),[key,r])
            record('citation',key,support)
          }
          const version=section('version')
          const steps=[0,1,0,2,0,3,0,4,0,4]
          for(const [i,j] of steps.entries()){
            await press(version.locator('.buttons button').nth(j))
            const r=await read(version)
            check(r.notes.length===[1,1,2,2,2,2,3,3,3,3][i]&&r.allowed===(i!==7&&i!==8),[i,r])
            if(i===4)check(r.event.includes('source_stale'),r)
            if(!r.allowed)check(!r.candidate&&r.notes.every(v=>v.visibility==='redacted'&&!v.source&&!v.review),r)
            if(i===9){
              check(same(r.notes.map(v=>v.visibility),['historical','historical','current'])&&same(r.notes.map(v=>v.review),['unreviewed','supported','unreviewed']),r)
              if(px===17)await capture(version,'version')
            }
            record('version',i,j,r.head,r.allowed,r.notes.length)
          }
          const receipts=section('receipt')
          for(const phase of ['before_commit','after_commit','confirmed']){
            await choose(receipts,0,phase)
            for(const retry of ['same','changed','new_operation','new_note']){
              await choose(receipts,1,retry)
              const r=await read(receipts),prior=phase!=='before_commit'
              const expected=prior?({same:'original_receipt',changed:'operation_conflict',new_operation:'note_revision_conflict',new_note:'committed'})[retry]:'committed'
              check(r.response.outcome===expected&&r.database_notes_before===Number(prior)&&r.database_notes_after===(prior&&retry==='new_note'?2:1),r)
              record('receipt',phase,retry,expected)
            }
          }
          const den=section('denominator')
          for(const [n,a,l,f] of [[12,9,8,6],[12,9,8,7],[12,0,0,0],[0,0,0,0],[12,5,8,6],[12,9,8,9]]){
            await set(den,[n,a,l,f])
            const r=await read(den)
            check(l>a||f>l?r.error==='inconsistent_counts':r.ok&&r.support_given_answer.value===(a?f/a:null)&&r.support_all.value===(n?f/n:null),r)
            record('counts',n,a,l,f,r.ok)
          }
          const transcript=main.locator('.evidence-transcript')
          await press(transcript.locator('.reset'))
          for(const [i,key] of ['B5','B6'].entries()){
            await press(transcript.locator('.tabs button').nth(i))
            const v=s.asr[key]
            await press(transcript.locator('.compare'))
            check((await transcript.locator('.reference-text').textContent())===v.reference,key)
            for(let j=0;j<4;j++){
              await press(transcript.locator('.samples button').nth(j))
              const needle=await transcript.locator('input').inputValue()
              const expected=[]
              for(let pos=0;pos<v.transcript.length;pos++)if(v.transcript.startsWith(needle,pos))expected.push('['+pos+', '+(pos+needle.length)+')')
              check(same(await transcript.locator('.matches span').allTextContents(),expected)&&await transcript.locator('.transcript').textContent()===v.transcript,[key,needle,expected])
              if(i===0&&j===0&&px===22)await capture(transcript,'quote')
              record('quote',key,j,needle,expected)
            }
          }
          for(const el of await main.locator('img[src*="/114-evidence/"]').all()){
            await el.scrollIntoViewIfNeeded()
            await el.evaluate(n=>n.decode())
            check(await el.evaluate(n=>n.naturalWidth>0),id)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('ZIP '+(url.includes('dev2-local')?'256.6 KB':url.includes('version-walkthrough')?'243.5 KB':url.includes('evidence-transcripts')?'13.6 KB':'161.8 KB')),[url,label])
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
