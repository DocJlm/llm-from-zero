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
      const hit=(box,name)=>press(box.getByRole('button',{name,exact:true}))
      const main=p.locator('main')
      for(const [key,slug] of Object.entries(slugs)){
        const id=Number(key)
        await p.emulateMedia({colorScheme:'light'})
        check((await p.goto(base+slug,{waitUntil:'networkidle'})).ok(),slug)
        await p.evaluate(()=>document.fonts.ready)
        if(id===501){
          const q=main.locator('summary').filter({hasText:'另一行得到 3'})
          await press(q)
          check(await q.evaluate(e=>e.parentElement.open),501)
        }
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
          const toggle=async el=>{
            await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
            if(touch)await el.tap()
            else await el.press('Space')
          }
          if(id===502){
            const box=main.locator('.byte-merge')
            await box.locator('select').first().selectOption({index:0})
            const select=box.locator('select').last()
            for(const [round,ids] of [[0,[65,73,32,65,73]],[1,[257,32,257]],[2,[258,257]]]){
              await select.selectOption(String(round))
              const found=JSON.parse(await box.locator('.trace code').last().innerText())
              check(found.join()===ids.join(),[round,found])
              check((await box.getByRole('status').innerText()).includes('AI AI'),round)
              record('bpe',round,found)
            }
            const pair=main.locator('.animal-lab')
            for(let i=0;i<3;i++){
              const radio=pair.getByRole('radio').nth(i)
              if(!await radio.isChecked())await toggle(radio)
              await hit(pair,i===2?'第一题选 A，第二题选 B':'两题都只选 A')
              const avg=await pair.locator('.metrics strong').first().innerText()
              check(avg===(i===2?'100%':'50%'),[avg,i])
              record('pair',i,avg)
            }
          }
          if(id===503){
            const box=main.locator('.tied-tables')
            for(const [size,expected] of [['四行小表',8],['Qwen1.5',155582464]]){
              await hit(box,size)
              for(const shared of [false,true]){
                await hit(box,shared?'共用一张表':'各用一张表')
                const value=Number((await box.locator('.delta').innerText()).replace(/[^0-9]/g,''))
                check(value===(shared?expected:0),[size,shared,value])
                record(size,shared,value)
              }
            }
          }
          if(id===504){
            const box=main.locator('.block-reader')
            const tail=box.getByRole('checkbox')
            for(const [lookback,keep,total,missing] of [[0,true,13,9],[2,true,13,3],[0,false,10,6]]){
              if(await tail.isChecked()!==keep)await toggle(tail)
              await box.locator('select').last().selectOption(String(lookback))
              const dd=await box.locator('dd').allTextContents()
              check(dd[2]===total+' 个'&&dd[3]===missing+' 个',dd)
              record(lookback,keep,total,missing)
            }
          }
          if(id===505){
            const box=main.locator('.greedy-demo')
            for(const bits of [16,32]){
              await hit(box,'FP'+bits)
              const result=await box.getByRole('status').innerText()
              check(result.includes(bits===16?'选 1':'选 6')&&(bits===16||!result.includes('选 1')),result)
              record('precision',bits,bits===16?1:6)
            }
            const other=main.locator('.sampling-lab')
            await other.getByLabel('Top-k').selectOption('2')
            await other.getByLabel('Top-p').selectOption('0.6')
            const v=await other.locator('.probability span:last-child').allTextContents()
            check(v.join()==='100.00%,0.00%,0.00%,0.00%',v)
            record('filter',v)
            await hit(other,'恢复四项原分布')
          }
          if(id===506){
            const box=main.locator('.window-scores')
            for(const c of cases){
              await hit(box.locator('.stride'),String(c.stride))
              const values=await box.locator('dd').allTextContents()
              check(values[0]===c.stats.perplexity.toFixed(6)&&values[1]===(c.stats.bits_per_byte?.toFixed(6)??'覆盖不全'),values)
              check((await box.locator('.counts').innerText()).includes('共计 '+c.stats.valid_tokens+' 项'),c.stride)
              for(let pos=1;pos<=8;pos++){
                const card=box.locator('.positions button').nth(pos-1)
                await press(card)
                const row=c.rows.find(x=>x.position===pos)
                const info=await box.locator('.focus-row').innerText()
                check(await card.getAttribute('aria-pressed')==='true'&&info.includes('位置 '+pos+' 的'),info)
                check(row?info.includes(row.context.map(t=>t==='<BOS>'?'BOS':t).join('、'))&&info.includes(row.nll.toFixed(6)):info.includes('不计入分母'),info)
                if(c.stride===4&&pos===5)check(info.includes('位置 4 本身漏计')&&info.includes('3.506558'),info)
                record(c.stride,pos,values[0],row?row.nll:null)
                if(px===(touch?22:17)&&pos===4&&[1,4].includes(c.stride))await capture(box,c.stride)
              }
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
          check(label.includes('54.2 KB'),[url,label])
          const response=await ctx.request.get(url)
          check(response.ok(),url)
          links.push([width,id,url.slice(base.length),(await response.body()).length])
        }
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
