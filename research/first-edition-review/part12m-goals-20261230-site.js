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
          const box=main.locator('.pipeline-live')
          const slider=box.locator('input')
          const frameEl=main.locator('iframe[src*="pipeline-schedules-reference"]')
          await frameEl.scrollIntoViewIfNeeded()
          const frame=main.frameLocator('iframe[src*="pipeline-schedules-reference"]')
          const url=await frameEl.evaluate(el=>el.src)
          check(url===await main.getByText('单独打开完整时间图',{exact:true}).evaluate(a=>a.href),url)
          const hash=await p.evaluate(async u=>{
            const buf=await (await fetch(u)).arrayBuffer()
            return [...new Uint8Array(await crypto.subtle.digest('SHA-256',buf))].map(v=>v.toString(16).padStart(2,'0')).join('')
          },url)
          check(hash==='49ce3f21212cf75599425a583a506e5fae805ec60095f06feee088df7de78c79',hash)
          for(const [key,plan] of Object.entries(cases.variants)){
            const menu=frame.locator('#case-select')
            await menu.selectOption(key)
            const chart=frame.locator('#timeline')
            const bars=chart.locator('.event')
            check(await bars.count()===64,[key,'missing events'])
            await bars.first().press('End')
            check(await bars.last().getAttribute('aria-pressed')==='true','End')
            await bars.last().press('ArrowLeft')
            check(await bars.nth(62).getAttribute('aria-pressed')==='true','left')
            await bars.nth(62).press('ArrowRight')
            await bars.last().press('Home')
            check(await bars.first().getAttribute('aria-pressed')==='true','Home')
            const inspected=await chart.evaluate((svg,plan)=>{
              const d=svg.ownerDocument
              const label=id=>d.getElementById(id).textContent
              const nodes=[...svg.querySelectorAll('.event')]
              const events=new Map(plan.events.map(e=>[e[0],e]))
              for(const [index,[id,start,end,preds]] of plan.events.entries()){
                const node=nodes[index]
                node.focus()
                const stage=Number(id[1]),micro=Number(id[4])
                const first=events.get('s'+stage+'/F'+micro)[1],last=events.get('s'+stage+'/B'+micro)[2]
                if(node.getAttribute('aria-pressed')!=='true'||!label('event-title').startsWith((index+1)+' / 64 · '+id+' ·')||
                   !label('event-time').includes('['+start+', '+end+')')||
                   !label('event-active').includes('['+first+', '+last+')')||
                   !label('event-active').includes([64,48,32,16][stage]+' B')||
                   !preds.every(k=>label('event-pred').includes(k+'（结束 '+events.get(k)[2]+'）')))
                  return [id,...['event-title','event-time','event-active','event-pred'].map(label)]
              }
              return nodes.length
            },plan)
            check(inspected===64,[key,inspected])
            record('frame',key,inspected,hash)
            await box.locator('select').selectOption(key)
            await slider.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
            await slider.press('Home')
            for(let t=0;t<=plan.time;t++){
              if(t)await slider.press('ArrowRight')
              const got=await box.evaluate(el=>[Number(el.querySelector('input').value),
                parseInt(el.querySelector('.result b').innerText),Array.from(el.querySelectorAll('.stage'),s=>
                  [s.querySelector('b').innerText,Array.from(s.querySelectorAll('.busy'),e=>Number(e.innerText))])])
              const active=[0,1,2,3].map(s=>{
                const ids=[0,1,2,3,4,5,6,7].filter(m=>plan.events.find(e=>e[0]==='s'+s+'/F'+m)[1]<=t&&
                  t<plan.events.find(e=>e[0]==='s'+s+'/B'+m)[2])
                return [ids.length+' 份 · '+ids.length*[64,48,32,16][s]+' B',ids]
              })
              check(JSON.stringify(got)===JSON.stringify([t,plan.totals[t],active]),[key,t,got])
              record(key,t,got[1],active.map(a=>a[1].join('')))
              if(key===(px===17?'0':'1')&&t===12)await capture(box,'time'+px)
            }
          }
          for(const [name,t] of [['前一时刻',52],['后一时刻',53]]){
            await press(box.getByRole('button',{name}))
            check(await slider.inputValue()===String(t),name)
            record('step',t)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('2.7 MB'),[url,label])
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
