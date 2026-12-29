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
          const box=main.locator('.vit-grid')
          const svg=box.locator('svg.map')
          const fit=el=>el.scrollWidth<=el.clientWidth+1
          const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
          const select=box.locator('.pick select')
          const coords=box.locator('.coords select')
          const round=x=>Number(x.toFixed(6))
          for(const [sid,grid] of Object.entries(cases.variants)){
            await select.selectOption(sid)
            const {rows,cols,layers}=grid
            for(const [layer,line] of Object.entries(layers)){
              await press(box.locator('button').nth(layer==='1'?0:1))
              await coords.nth(0).selectOption("6")
              await coords.nth(1).selectOption("6")
              const count=rows*cols
              check(await svg.locator('rect').count()===count+2,[sid,layer,'map'])
              const observe=async (action,patch)=>{
                const got=await box.evaluate(el=>['.value','.sum','.self','.token','.bounds','.formula'].map(s=>el.querySelector(s).textContent))
                const x=patch%cols,y=Math.floor(patch/cols)
                const total=line.slice(1).reduce((a,b)=>a+b,0)
                check(got[0]===line[patch+1].toFixed(8)&&got[1]===total.toFixed(6)&&got[2]===line[0].toFixed(6),[sid,layer,action,patch,got])
                check(got[3]==='序列位置 '+(patch+1)+'，总长 '+(count+1)&&got[4].includes('['+16*x+', '+16*(x+1)+')')&&got[4].includes('['+16*y+', '+16*(y+1)+')'),got)
                check(got[5]===y+' × '+cols+' + '+x+' = '+patch&&await box.evaluate(fit),[sid,layer,got])
                record('vit',sid,layer,action,patch,got.slice(0,3))
              }
              await observe('coordinate',6*cols+6)
              if(layer==='12'&&sid===(px===17?'grid-224x336':'grid-224x224'))await capture(box,'grid'+px)
              if(touch){
                await svg.evaluate(e=>e.scrollIntoView({block:'center'}))
                const {x,y,width,height}=await svg.boundingBox()
                await p.touchscreen.tap(x+width*(cols-.5)/cols,y+height*(rows-.5)/rows)
                await observe('move',count-1)
              }else{
                await svg.press('ArrowRight')
                await svg.press('ArrowDown')
                await observe('move',7*cols+7)
              }
              await press(box.locator('button').last())
              await observe('largest',line.indexOf(Math.max(...line.slice(1)),1)-1)
            }
          }
          for(const mode of ['patch','position','attention']){
            const panel=main.locator('.visual-sequence.'+mode)
            const read=async key=>JSON.parse((await panel.locator('[data-value="'+key+'"]').textContent()).replace(/^= /,''))
            for(const group of cases.scores[mode]){
              const sid=group.id
              await panel.locator('#vs-'+mode+'-case').selectOption(sid)
              if(mode==='position'){
                for(let d=0;d<4;d++){
                  await panel.locator('#vs-position-dimension').selectOption(String(d))
                  const expected=group.grid.flatMap((line,y)=>line.map((cell,x)=>'目标位置('+y+','+x+')，第'+d+'维值'+round(cell[d])))
                  const labels=await panel.locator('.target-cell').evaluateAll(items=>items.map(b=>b.getAttribute('aria-label')))
                  check(same(labels,expected),[sid,d,labels.slice(0,2)])
                }
                for(const [j,items] of group.grid.flat().entries()){
                  await press(panel.locator('.target-cell').nth(j))
                  const values=await read('position')
                  check(same(values,items.map(round))&&await panel.evaluate(fit),[sid,j,values])
                  record(mode,sid,j,values)
                }
                continue
              }
              for(const [i,image] of group.images.entries()){
                if(group.images.length>1)await panel.locator('#vs-'+mode+'-image').selectOption(String(i))
                if(mode==='patch'){
                  for(const [j,v] of image.patches.entries()){
                    await press(panel.locator('.patch-choice').nth(j))
                    const a=await read('patch'),b=await read('projection')
                    check(same(a,v.map(round))&&same(b,image.projection[j].map(round))&&await panel.evaluate(fit),[sid,i,j,a,b])
                    record(mode,sid,i,j,a,b)
                  }
                  continue
                }
                for(const [l,heads] of image.layers.entries()){
                  await panel.locator('#vs-attention-layer').selectOption(String(l))
                  for(const [h,head] of heads.entries()){
                    await panel.locator('#vs-attention-head').selectOption(String(h))
                    const q=l===0?0:head.probabilities.length-1
                    const k=sid==='E07'||sid==='E08'?4:Math.min(q+1,head.probabilities.length-1)
                    await panel.locator('#vs-attention-query').selectOption(String(q))
                    await panel.locator('#vs-attention-key').selectOption(String(k))
                    const wanted=head.probabilities.flatMap((a,y)=>a.map((n,x)=>head.allowed[y][x]?n.toFixed(3):'×'))
                    const all=await panel.locator('tbody td').allTextContents()
                    const prob=await panel.locator('[data-value="probability"]').textContent()
                    check(same(all,wanted)&&prob==='概率 '+head.probabilities[q][k].toFixed(6),[sid,i,l,h,prob])
                    check(same(await read('encoded'),image.encoded[q].map(round))&&same(await read('logits'),image.logits.map(round))&&same(await read('sequence'),image.sequence[q].map(round))&&await panel.evaluate(fit),[sid,i,l,h])
                    record(mode,sid,i,l,h,q,k,prob,all.length)
                    if(sid==='E07'&&l===0&&h===0)await capture(panel,'mask'+px)
                  }
                }
              }
            }
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["# image的轴依次是[B,H,W,C]，H/W均已检查可整除。\nB, H, W, C = image.shape\nph, pw = 2, 2\ngh, gw = H // ph, W // pw\nseparated = image.reshape(B, gh, ph, gw, pw, C)\ngrouped = separated.transpose(0, 1, 3, 2, 4, 5)\npatches = grouped.reshape(B, gh * gw, ph * pw * C)","python -X utf8 -B labs/98-visual-sequence/run.py --case E02 --output labs/98-visual-sequence/results/my-e02"]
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
          check(label.includes('ZIP 3.8 MB'),[url,label])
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
