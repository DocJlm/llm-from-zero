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
          const box=main.locator('.small-updates')
          const options=box.locator('.options [role=group]')
          for(const [key,[gap,rows]] of Object.entries(cases.variants)){
            const [format,sign,u]=key.split('/')
            const labels=[format,sign==='1'?'加上':'减去',u+' 份']
            for(const [i,label] of labels.entries()){
              const b=options.nth(i).getByRole('button',{name:label,exact:true})
              if(await b.getAttribute('aria-pressed')!=='true')await press(b)
              check(await b.getAttribute('aria-pressed')==='true',[key,i])
            }
            for(const [step,[d,m,c,tie]] of rows.entries()){
              await press(box.locator('.steps button').nth(step))
              const out=await box.evaluate(e=>[e.querySelector('.steps [aria-pressed=true]').innerText,
                e.querySelector('strong').innerText,Number(e.querySelector('.quiet b').innerText),
                ...Array.from(e.querySelectorAll('.line'),el=>[el.querySelector('b').innerText,el.querySelector('.kv span').innerText]),
                e.querySelector('.result').innerText])
              const row=n=>[String(1+n/8192),(n>0?'+':'')+n+' 份']
              const expected=[String(step),'第 '+step+' 步',gap,row(d),row(m),row(c)]
              check(JSON.stringify(out.slice(0,6))===JSON.stringify(expected),[key,out,expected])
              const msg=out[6].replace(/\s+/g,'')
              check(tie?msg.includes('落在第'+Math.abs(c)/gap+'格'):m===c?msg.includes('精确写下'):msg.includes('从'+(1+m/8192)+'开始'),[out,key])
              check(await box.evaluate(el=>Array.from(el.querySelectorAll('button,.kv,.line,.result'))
                      .every(x=>x.scrollWidth<=x.clientWidth+1)),[width,px,key,step])
              record(key,step,out)
              if(key==='FP16/-1/1'&&step===(px===17?2:6))await capture(box,'mid'+px)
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
