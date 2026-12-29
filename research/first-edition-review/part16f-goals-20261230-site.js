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
          const cmds=["[\n  {\n    \"role\": \"user\",\n    \"content\": [\n      {\"type\": \"image\", \"asset_id\": \"G01-P1\"},\n      {\"type\": \"text\", \"text\": \"请读出第一页第1行VALUE列的数字，用“VALUE是数字。”回答。\"}\n    ]\n  },\n  {\"role\": \"assistant\", \"content\": \"VALUE是18。\"}\n]","targets = labels[:, 1:]\ncount = (targets != -100).sum()\nloss_sum = torch.nn.functional.cross_entropy(\n    logits[:, :-1].float().reshape(-1, logits.shape[-1]),\n    targets.reshape(-1), ignore_index=-100, reduction=\"sum\"\n)\nloss_mean = loss_sum / count","{\n  \"rejected_span\": [6, 8],\n  \"chosen_span\": [6, 8],\n  \"before\": \"81\",\n  \"after\": \"18\"\n}","python run.py --out results/my-data --cases all\npython audit_model_inputs.py --out results/my-encoding\npython check_tiny_model.py --out results/my-tiny\npython prepare_evaluation.py --out results/my-evaluation"]
          const blocks=main.locator('div.language-json,div.language-python,div.language-shell')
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
          const panel=mode=>main.locator('.instruction-lab[data-mode="'+mode+'"]')
          const copy=async box=>{
            await press(box.locator('.copy-row button'))
            return JSON.parse(await p.evaluate(()=>window.copied.at(-1)))
          }
          const d=cases.variants
          const evidence=panel('evidence')
          for(const v of d.evidence){
            await evidence.locator('select').selectOption(v.id)
            same(await evidence.locator('.answer').textContent(),v.answer)
            const items=await evidence.locator('img').evaluateAll(els=>Promise.all(els.map(async e=>{
              await e.decode()
              return e.src
            })))
            check(items.includes(base+d.images[v.image].url.slice(1)),items)
            const a=await copy(evidence)
            same(a.evidence,v.evidence)
            record('visible',v.id,a.image.id,a.answer)
          }
          const graph=panel('graph')
          for(const on of [false,true])for(const split of ['train','dev']){
            await graph.locator('select').selectOption(split)
            const cb=graph.locator('input')
            if(await cb.isChecked()!==on){
              if(touch)await cb.tap()
              else await cb.press('Space')
            }
            const a=await copy(graph)
            same([a.comparison_edge_enabled,a.b_split,a.components.length,a.components.some(c=>c.conflict)],[on,split,on?2:3,on&&split==='dev'])
            record('graph',on,split,await graph.locator('[data-value=component-count]').textContent())
          }
          const mixture=panel('mixture')
          for(const [s,l] of [[1,1],[3,1],[1,3],[12,1]]){
            await mixture.locator('input').first().fill(String(s))
            await mixture.locator('input').last().fill(String(l))
            await mixture.locator('input').last().press('Tab')
            const a=await copy(mixture)
            same([a.short,a.long,a.targets,a.tokenMean,a.recordMean],[s,l,2*s+6*l,(2*s+18*l)/(2*s+6*l),(s+3*l)/(s+l)])
            record('mixed',s,l,a.targets,a.tokenMean,a.recordMean)
          }
          const lab=panel('labels')
          const range=lab.locator('input[type=range]')
          for(const [sid,v] of Object.entries(d.labels)){
            await lab.locator('select').first().selectOption(sid)
            for(const [policy,labels] of Object.entries(v.labels)){
              await lab.locator('select').last().selectOption(policy)
              same(await lab.locator('[data-value=target-count]').textContent(),v.length+'个输入位置 · '+v.targets[policy]+'个有效目标')
              await range.press('Home')
              const choices=lab.locator('.button-row button')
              const indices=[0,...(v.images.length?[v.images[0].token_interval[0]]:[]),...labels.flatMap((x,i)=>x===-100?[]:[i])]
              for(const i of indices){
                if(i===0)await range.press('Home')
                else if(labels[i]===-100)await press(choices.nth(2))
                else{
                  if(i===indices.find(x=>labels[x]!==-100))await range.press('Home')
                  await press(choices.last())
                }
                same(await range.inputValue(),String(i))
                const pred=await lab.locator('[data-value=prediction-position]').textContent()
                same(pred,labels[i]===-100?'位置'+i+'不是预测目标，仍可作为输入条件。':'logit位置'+(i-1)+' → 目标位置'+i+'，目标ID为'+labels[i]+'。')
                record('target',sid,policy,i,labels[i])
              }
            }
          }
          const batch=panel('batch')
          for(const [i,key] of ['right','left'].entries()){
            await press(batch.locator('.button-row button').nth(i))
            const value=await copy(batch)
            same(value.rows,d.batch[key].rows)
            record('batch',key,value.targets,value.patches)
          }
          for(const [mode,options] of [['preference',d.preferences],['scoring',d.scoring]]){
            const box=panel(mode)
            for(const [sid,r] of Object.entries(options)){
              await box.locator('select').selectOption(sid)
              const got=await copy(box)
              same(got.id,sid)
              if(mode==='preference'){
                same(got.branches,r.branches)
                record('pair',sid,got.branches.chosen.weight_sum,got.branches.rejected.weight_sum)
              }else{
                same(got.score,r.score)
                const ok=await box.locator('[data-value=score-success]').textContent()
                same(ok,r.score.success===null?'未自动判断':r.score.success?'是':'否')
                record('score',sid,ok)
              }
            }
          }
          const box=main.locator('.instruction-window')
          for(const [policy,data] of Object.entries(cases.scores)){
            await box.locator('select').first().selectOption(policy)
            for(const r of data.windows){
              await box.locator('select').last().selectOption(String(r.update))
              const last=cases.scores.last_assistant.windows[r.update-1]
              const all=cases.scores.all_assistant.windows[r.update-1]
              const extra=all.microbatches.map((v,i)=>v.tokens-last.microbatches[i].tokens)
              const rows=await box.locator('tbody tr').evaluateAll(rs=>rs.map(r=>Array.from(r.cells,e=>e.textContent)))
              same(rows,r.microbatches.map((v,i)=>[v.id,String(v.tokens),String(extra[i]),v.nll.toFixed(4)]))
              const means=await box.locator('.means b').allTextContents()
              const avg=r.microbatches.reduce((s,v)=>s+v.nll/v.tokens,0)/8
              same(means,[r.mean_nll.toFixed(5),avg.toFixed(5)])
              const message=await box.locator('.comparison').textContent()
              check(message.includes('多 '+(all.targets-last.targets)+' 个目标'),message)
              if(touch)check(await box.locator('table').evaluate(el=>el.scrollWidth<=el.clientWidth+1),['window',width,px])
              record('update',policy,r.update,means,extra)
              if(r.update===1&&policy===(px===17?'last_assistant':'all_assistant'))await capture(box,'training'+px)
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
          check(label.includes('ZIP 19.9 MB'),[url,label])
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
