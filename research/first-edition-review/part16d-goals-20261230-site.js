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
          const cmds=["# 示意训练结构，不是完整模型加载脚本\nvision.requires_grad_(False)\nlanguage.requires_grad_(False)\nconnector.requires_grad_(True)\nwith torch.no_grad():\n    visual_features = vision(pixels)\nvisual_prefix = connector(visual_features)\nloss = language_loss(visual_prefix, text_inputs, labels)  # 这里保留自动微分\nloss.backward()","python run.py --output results/my-run\npython check_autograd.py --output results/my-autograd"]
          const blocks=main.locator('div.language-python,div.language-powershell')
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

          const fmt=value=>String(Number(value.toFixed(6)))
          const same=(a,b)=>check(JSON.stringify(a)===JSON.stringify(b),[a,b])
          const modes=['projection','query','resampler','gates','media','labels']
          for(const mode of modes){
            const box=main.locator('.connector[data-mode='+mode+']')
            const select=box.locator('select')
            const options=await select.locator('option').evaluateAll(ls=>ls.map(el=>el.value))
            for(const sid of options){
              await select.selectOption(sid)
              const {input,result:a}=cases.variants[sid]
              same(await box.getAttribute('data-case'),sid)
              if(mode==='projection'){
                same(await box.locator('[data-value=projected]').allTextContents(),a.output.map(v=>'['+v.map(fmt).join(', ')+']'))
              }else if(mode==='gates'){
                for(const key of Object.keys(a.gradients)){
                  same(await box.locator('[data-gradient='+key+']').textContent(),fmt(a.gradients[key]))
                  same(await box.locator('[data-after='+key+']').textContent(),fmt(a.after[key]))
                }
              }else if(mode==='query'||mode==='resampler'){
                const query=mode==='query'
                const rows=query?a.mask:a.probabilities
                const r=rows.length-1,c=rows[0].length-1
                const cells=box.locator('td button')
                same(await cells.allTextContents(),rows.flat().map(v=>query?(v?'允许':'—'):v.toFixed(3)))
                if(touch)await press(cells.last())
                else{
                  await cells.first().focus()
                  for(let i=0;i<r;i++)await p.keyboard.press('ArrowDown')
                  for(let j=0;j<c;j++)await p.keyboard.press('ArrowRight')
                }
                same(await box.locator('td.selected').evaluate(e=>[+e.dataset.row,+e.dataset.column]),[r,c])
                const val=await box.locator('[data-value='+(query?'visibility':'attention')+']').textContent()
                same(val,(query?(rows[r][c]?'允许读取':'禁止读取'):'Logit '+fmt(a.scores[r][c]))+' · 权重 '+fmt(query?a.weights[r][c]:rows[r][c]))
                record('matrix',sid,rows.flat().length,r,c,val)
              }else{
                const choices=box.locator('.position-list button')
                const total=(a.phi||a.labels).length
                same(await choices.count(),total)
                for(let i=0;i<total;i++){
                  await press(choices.nth(i))
                  same(await choices.nth(i).getAttribute('aria-pressed'),'true')
                  if(mode==='media'){
                    const nums=await box.locator('[data-value=direct],[data-value=history]').allTextContents()
                    same(nums,[fmt(a.direct_values[i]),fmt(a.history_values[i])])
                    record('media',sid,i,nums)
                  }else{
                    const pred=await box.locator('[data-value=prediction]').textContent()
                    const t=a.targets.find(v=>v.target_position===i)
                    if(t)same(pred,'logit位置 '+t.logit_position+' → 目标位置 '+i+'，ID '+t.target_id)
                    else check(pred.startsWith('这里不作为预测目标'),pred)
                    same(await box.locator('[data-value=label-loss]').textContent(),a.target_count+'个有效目标 · 平均Loss '+fmt(a.loss))
                    record('label',sid,i,a.labels[i],pred)
                  }
                }
              }
              await press(box.locator('button.copy'))
              const copied=JSON.parse(await p.evaluate(()=>window.copied.at(-1)))
              same(copied,{case_id:sid,mode,input,result:a})
              record('copied',mode,sid)
              if(sid==='D02')await capture(box,'shift'+px)
            }
          }
          const box=main.locator('.connector-slots')
          const range=box.locator('input[type=range]')
          const ids=['red_circle_center','blue_square_center']
          for(const [h,row] of cases.scores.entries()){
            await box.locator('select').first().selectOption(row.geometry)
            await box.locator('select').last().selectOption(row.diagnostic)
            const steps=[4,5,580,581,582,583,1158,1159,5,583,0,1176]
            for(const [i,pos] of steps.entries()){
              if(i<8)await press(box.locator('.edges button').nth(i))
              else if(i<10)await press(box.locator('.segments button').nth(i-8))
              else await range.press(i===10?'Home':'End')
              same(await range.inputValue(),String(pos))
              const slot=row.span_starts.findIndex((x,k)=>pos>=x&&pos<row.span_ends_exclusive[k])
              const head=await box.locator('.result .kv').first().locator('b,span').allTextContents()
              const token=slot>=0?32000:({0:1,4:29871,581:29871,582:13,1159:29871,1176:29901})[pos]
              same(head,['位置 '+pos,'ID '+token])
              const description=await box.locator('.at').textContent()
              const nums=await box.locator('.distance b').allTextContents()
              if(slot>=0){
                const n=pos-row.span_starts[slot]
                const name=row.image_order[slot]===ids[0]?'红圆':'蓝方'
                same(description,name+'的图块 '+n+'，第 '+Math.floor(n/24)+' 行、第 '+n%24+' 列（从 0 数）。')
                same(nums,ids.map(id=>row.slot_mean_abs_differences[slot][row.image_order.indexOf(id)].toFixed(9)))
              }else{
                check(description.includes('文本侧'),description)
                same(nums,[])
              }
              record('slot',h,i,pos,slot,token,nums)
              if(h===1&&i===5)await capture(box,'slots'+px)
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
          check(label.includes('ZIP 8.4 MB'),[url,label])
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
