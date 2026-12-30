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
          const cmds=["def collapse(path, blank=0):\n    result = []\n    previous = None\n    for label in path:\n        if label != previous and label != blank:\n            result.append(label)\n        previous = label\n    return result","import torch\nimport torch.nn.functional as F\n\nlogits = torch.log(torch.tensor(P, dtype=torch.float64))\nlogits.requires_grad_()\nlog_probs = logits.log_softmax(dim=-1)\n\nloss = F.ctc_loss(\n    log_probs,                  # [T, C]，这里是[3, 3]\n    torch.tensor([1, 2]),        # 目标“看书”，不能含blank0\n    torch.tensor(3),             # 有效输出时间位置数\n    torch.tensor(2),             # 目标标签数\n    blank=0,\n    reduction=\"none\",\n    zero_infinity=False,\n)\nloss.backward()","# 作者按真实分词器编号组成的移位示例；不是训练程序导出的样本。\nsequence = [50258, 50260, 50359, 50363, 4200, 2930, 99, 50257]\ndecoder_input = sequence[:-1]\nnext_token_target = sequence[1:]","import torch\n\np = torch.tensor([\n    [0.2, 0.6, 0.2],\n    [0.5, 0.4, 0.1],\n    [0.2, 0.2, 0.6],\n    [0.01, 0.98, 0.01],\n], dtype=torch.float64)\nlogits = p.log().unsqueeze(0).repeat(2, 1, 1).requires_grad_()\nlog_probs_TNC = logits.log_softmax(dim=-1).transpose(0, 1)\ntargets = torch.tensor([1, 2, 1], dtype=torch.long)\ninput_lengths = torch.tensor([3, 3], dtype=torch.long)\ntarget_lengths = torch.tensor([2, 1], dtype=torch.long)\nlosses = torch.nn.CTCLoss(blank=0, reduction=\"none\")(\n    log_probs_TNC, targets, input_lengths, target_lengths\n)"]
          const blocks=main.locator('div.language-python')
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

          const same=(a,b)=>check(JSON.stringify(a)===JSON.stringify(b),[a,b])
          const d=cases.variants
          const panel=name=>main.locator('.speech-lab[data-asr-mode='+name+']')
          const copy=async box=>{
            await press(box.locator('footer button'))
            return JSON.parse(await p.evaluate(()=>window.copied.at(-1)))
          }
          const collapse=panel('collapse')
          for(const [i,button] of [5,1,1,0,1,6].entries()){
            await press(collapse.locator('.button-row button').nth(button))
            const a=await copy(collapse)
            const merge=v=>v.filter((x,j)=>v[j-1]!==x)
            same(a.label,merge(a.input).filter(Boolean))
            same(a.wrong_order,merge(a.input.filter(Boolean)))
            record('collapse',i,a.input,a.label,a.wrong_order)
          }
          for(const mode of ['paths','posterior']){
            const box=panel(mode)
            for(const steps of [2,3])for(let target=0;target<4;target++){
              await box.locator('select').first().selectOption(String(target))
              await box.locator('select').nth(1).selectOption(String(steps))
              const a=await copy(box)
              same(a.target,[[1,2],[1,1],[1],[]][target])
              same(a.probabilities,d.ctc.probabilities.slice(0,steps))
              check(a.totalPaths===3**steps&&Math.abs(a.mass-a.dpMass)<1e-12,[steps,target])
              if(mode==='paths'){
                record('paths',steps,target,a.mass,a.paths.length)
              }else for(let t=0;t<steps;t++){
                await box.locator('select').last().selectOption(String(t))
                const values=await box.locator('.scroll-table tbody tr').evaluateAll(rs=>rs.map(r=>[...r.querySelectorAll('td')].map(v=>v.textContent.trim())))
                same(values.length,3)
                for(const [k,[p,q,g]] of values.entries()){
                  same(+p,a.probabilities[t][k])
                  if(a.mass>0)check(Math.abs(+q-a.posterior[t][k])<5.01e-7&&Math.abs(+g-a.gradient[t][k])<5.01e-7,[k,q,g])
                  else same([q,g],['未定义','未定义'])
                }
                record('posterior',steps,target,t,values)
              }
            }
          }
          const search=panel('search')
          for(const [id,item] of Object.entries(d.search)){
            await search.locator('select').first().selectOption(id)
            for(const key of Object.keys(item.traces)){
              await search.locator('select').last().selectOption(key)
              const a=await copy(search)
              same(a.saved_search,item.traces[key])
              record('search',id,key,a.greedy.path)
            }
          }
          const tok=panel('tokens')
          for(const [i,item] of d.tokens.roundtrips.entries()){
            await tok.locator('select').selectOption(String(i))
            for(const key of ['Home','End']){
              await tok.locator('input').press(key)
              const a=await copy(tok)
              same(a.tokenizer,item)
              same(a.window_offset,key==='Home'?0:60)
              record('tokens',i,a.window_offset,a.absolute_time.start,a.absolute_time.end)
            }
          }
          const win=panel('windows')
          for(const [id,item] of Object.entries(d.controls)){
            await win.locator('select').selectOption(id)
            const current=await copy(win)
            same(current,item)
            record('windows',id,current.decode_calls.length,current.output.segments.length)
          }
          const met=panel('metrics')
          for(const [id,modes] of Object.entries({...d.pairs,T12:{raw_codepoints:d.over100}})){
            await met.locator('select').first().selectOption(id)
            for(const [mode,item] of Object.entries(modes)){
              await met.locator('select').last().selectOption(mode)
              const a=await copy(met)
              same(a,item)
              record('metric',id,mode,a.alignment.distance,a.alignment.N)
            }
          }
          const cov=panel('coverage')
          for(const [key,item] of Object.entries(d.corpora)){
            await cov.locator('select').selectOption(key)
            const a=await copy(cov)
            same(a,item)
            record('coverage',key,a.complete_manifest,a.rows.map(r=>r.state))
          }
          const box=main.locator('.speech-reading')
          const edits=box.locator('.word-edits')
          const sources=new Map()
          const scores=cases.scores
          for(const [i,item] of scores.english.entries()){
            await box.locator('select').first().selectOption(item.id)
            for(const [key,row] of Object.entries(item.conditions)){
              await box.locator('select').last().selectOption(key)
              const ref=item.id+'/'+key
              const audio=box.locator('audio')
              if(row.audio){
                const src=await audio.evaluate(e=>e.src)
                same(src,base+'labs/clock-asr-samples/'+row.audio.file)
                sources.set(src,row.audio)
              }else same(await audio.count(),0)
              same(await box.locator('.transcript').allTextContents(),[row.whisper.raw||'（空输出）',row.ctc.text||'（空输出）'])
              record('reading',ref,row.ctc.frames,row.ctc.blanks)
              const slider=box.locator('input[type=range]')
              for(const action of ['Home','End','ArrowLeft']){
                await slider.press(action)
                const index=Number(await slider.inputValue())
                const [l,r,label]=row.ctc.runs.find(([a,b])=>a<=index&&index<b)
                const shown=await box.locator('.frame-value').textContent()
                check(shown.includes('['+l+', '+r+')')&&shown.includes(label==='<pad>'?'blank':label==='|'?'词边界':label),[ref,index,shown])
                record('frame',ref,action,index,l,r,label)
              }
              for(const [j,engine] of ['whisper','ctc'].entries()){
                await press(edits.locator('button').nth(j))
                const a=engine==='whisper'?row.whisper.scores.normalized:row.ctc.score
                same(await edits.locator('.counts').textContent(),'替换 '+a.S+' ＋ 删除 '+a.D+' ＋ 插入 '+a.I+' ＝ '+a.distance)
                const rate=await edits.locator('.rate').textContent()
                same(rate,a.N?a.distance+' / '+a.N+' 个参考词 · WER '+(100*a.distance/a.N).toFixed(1)+'%':'参考为空，只报插入 '+a.I+' 个词。WER 无定义。')
                const steps=scores.scripts[ref][engine]
                const units=scores.units[ref]
                const checkBox=edits.locator('input[type=checkbox]')
                for(const only of [true,false]){
                  if(await checkBox.isChecked()!==only){
                    if(touch)await checkBox.tap()
                    else await checkBox.press('Space')
                  }
                  const cells=await edits.locator('.word').evaluateAll(xs=>xs.map(el=>[el.classList[1],...[...el.children].slice(0,2).map(e=>e.textContent)]))
                  const expected=steps.filter(([op])=>!only||op!=='equal').map(([op,ri,hj])=>[op,
                    ri===null?'—':(ri+1)+units.reference[ri],hj===null?'—':(hj+1)+units[engine][hj]])
                  same(cells,expected)
                  if(!only&&engine==='ctc'&&i===2&&key===(px===17?'original':'relabelled'))await capture(edits,'words'+px)
                }
                record('alignment',ref,engine,a.S,a.D,a.I,a.N,rate)
              }
            }
          }
          same(sources.size,12)
          const urls=[...sources.keys()]
          same(await box.locator('.credit a').evaluate(el=>el.href),base+'labs/clock-asr-samples/CREDITS.txt')
          const files=await p.evaluate(async urls=>{
            const ctx=new OfflineAudioContext(1,16000,16000)
            const rows=[]
            for(const url of urls){
              const res=await fetch(url),bytes=await res.arrayBuffer()
              const hash=await crypto.subtle.digest('SHA-256',bytes)
              const decoded=await ctx.decodeAudioData(bytes)
              rows.push([url,Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join(''),decoded.duration])
            }
            return rows
          },urls)
          for(const [url,hash,sec] of files){
            const entry=sources.get(url)
            same(hash,entry.sha256)
            check(Math.abs(sec-entry.seconds)<=1/16000,entry.file)
            record('audio',entry.file,hash,sec)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes(url.includes('speech-clock')?'ZIP 5.2 MB':'ZIP 32.7 KB'),[url,label])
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
