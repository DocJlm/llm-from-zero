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
          const box=main.locator('.confidence-buckets')
          for(const [i,[k,r]] of Object.entries(cases.scores).entries()){
            await press(box.locator('button').nth(i))
            const got=await box.evaluate(el=>[el.querySelector('[aria-pressed=true]').innerText,el.querySelector('[role=status] b').innerText,
              Array.from(el.querySelectorAll('.bin'),v=>Array.from(v.querySelectorAll('b,span,.values'),x=>x.innerText)),
              Array.from(el.querySelectorAll('.point'),g=>{
                const a=g.querySelector('circle'),b=g.querySelector('line')
                return ['cx','cy'].map(k=>+a.getAttribute(k)).concat(['x1','y1','x2','y2'].map(k=>+b.getAttribute(k)))
              })])
            const rows=r.rows.map(([label,n,x,y])=>[label,n+' 份',n?'均值 '+x+' · 通过 '+y:'无样本'])
            const points=r.rows.filter(b=>b[1]).map(([label,n,x,y])=>[38+x*200,228-y*200,38+x*200,228-x*200,38+x*200,228-y*200])
            check(JSON.stringify(got)===JSON.stringify([k,r.ece.toFixed(3),rows,points]),[k,got,points])
            check(await box.evaluate(el=>Array.from(el.querySelectorAll('button,.bin,.kv')).every(e=>e.scrollWidth<=e.clientWidth+1)),k)
            record('bucket',k,got)
            if(k===(px===17?'2':'4'))await capture(box,'chart'+px)
          }
          const lab=main.locator('.calibration-threshold')
          const slider=lab.locator('input')
          for(const [k,r] of Object.entries(cases.variants)){
            const [strict,t]=k.split('-').map(Number)
            if(!t){
              await press(lab.locator('button').nth(strict))
              await slider.press('Home')
            } else await slider.press('ArrowRight')
            const got=await lab.evaluate(el=>[el.querySelector('button[aria-pressed=true]').innerText,
              el.querySelector('output').innerText,Array.from(el.querySelectorAll('li.kept strong'),v=>v.innerText),el.querySelector('p').innerText])
            const n=r.ids.length
            const expect=[strict?'严格高于':'至少达到',(t/10).toFixed(1),r.ids.map(i=>'CAL0'+i),'覆盖率 '+n+'/8，接受项中的错误比例'+(n?'为 '+r.errors+'/'+n:'未定义（没有接受项）')+'。']
            check(JSON.stringify(got)===JSON.stringify(expect),[k,got,expect])
            record(k,got)
            if(t===4 && strict===Number(px===22))await capture(lab,'threshold'+px)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        check(await main.locator('a[href*=".zip"]').count()===0,id)
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
