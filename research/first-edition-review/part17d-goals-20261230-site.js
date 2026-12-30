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
          const cmds=["python -B -X utf8 labs/118-controlled-comparisons/missing_cell.py --hide 11 --example 11001111 --example 11111100\npython -B -X utf8 labs/118-controlled-comparisons/missing_cell.py --hide 01 --example 00000000 --example 11111111","python -X utf8 labs/118-controlled-comparisons/compare_v1.py --input labs/118-controlled-comparisons/author-table-v1.json --output labs/118-controlled-comparisons/results/my-comparison"]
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
          const find=k=>main.locator('.cc-lab[data-comparison-mode="'+k+'"]')
          const choose=(box,i,v)=>box.locator('select').nth(i).selectOption(String(v))
          const read=async box=>JSON.parse(await box.locator('.cc-record pre').textContent()).result
          const fac=find('factorial'),rng=find('rng')
          for(const box of [fac,rng])await press(box.locator('footer button'))
          for(const mode of ['question','parent'])for(const factor of ['a','b']){
            await choose(fac,0,mode);await choose(fac,1,factor)
            const r=await read(fac),c=d[mode].contrasts
            check(r.factor===factor&&same(r.result,d[mode])&&r.average===c[factor+'_balanced_average']&&r.rows.length===8,[mode,factor])
            check(await fac.locator('.cc-main dd').textContent()===r.interaction,[mode,factor])
            record('factor',mode,factor,r.average,r.interaction)
          }
          for(const mode of ['shared','separate'])for(const draws of [2,3]){
            await choose(rng,0,mode);await choose(rng,1,draws)
            const r=await read(rng)
            check(same(r.current,d.rng[mode+(draws===2?'_two_draws':'_three_draws')])&&r.same===(draws===2||mode==='separate'),[mode,draws,r])
            if(px===22&&mode==='shared'&&draws===3)await capture(rng,'random')
            record('rng',mode,draws,r.same)
          }
          const box=main.locator('.missing-condition')
          await press(box.locator('.reset'))
          for(const hidden of ['00','01','10','11']){
            await choose(box,0,hidden)
            await press(box.locator('.presets button').nth(2))
            const results=await box.evaluate(async(el,[hidden,table])=>{
              const buttons=[...el.querySelectorAll('.ballot button')]
              const rows=[...el.querySelectorAll('.results .result')]
              const out=[]
              for(let j=0;j<256;j++){
                const k=j^(j>>1)
                if(j)buttons[7-Math.log2(j&-j)].click()
                await Promise.resolve()
                const bits=k.toString(2).padStart(8,'0')
                const score=[...bits].reduce((a,b)=>a+Number(b),0)
                const weighted=score+[...bits.slice(0,4)].reduce((a,b)=>a+Number(b),0)
                if(el.dataset.answer!==bits||el.dataset.hidden!==hidden||rows.length!==2)throw Error('ballot '+j)
                for(const [i,row] of rows.entries()){
                  const n=i?weighted:score,v=table.limits[row.dataset.mode][n]
                  const selected=[...row.querySelectorAll('.plot > div')].findIndex(p=>p.classList.contains('selected'))
                  const value=row.querySelector('.line b').textContent.replace('−','-')
                  const expectedIndex=hidden==='01'||hidden==='10'?(i?12:8)-n:n
                  if(selected!==expectedIndex||value!=='I = '+v||!row.querySelector('p').textContent.includes('得到零有 '+table.zero[i]+' 种'))throw Error([n,selected,value,v].join(' / '))
                }
                out.push([k,score,weighted])
              }
              return out
            },[hidden,s[hidden]])
            for(const r of results)record('ballot',hidden,...r)
            if(px===17&&hidden==='11'){
              await press(box.locator('.presets button').nth(0))
              await capture(box,'missing')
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
          const bytes=cases.packages[url.slice(base.length)].bytes
          const [divisor,unit]=bytes<1000?[1,'B']:bytes<999950?[1e3,'KB']:bytes<999950000?[1e6,'MB']:[1e9,'GB']
          check(label.includes('ZIP '+Math.round(bytes/(divisor/10))/10+' '+unit),[url,label])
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
