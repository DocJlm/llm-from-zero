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
          const box=main.locator('.training-budget')
          const bytes=n=>{
            const whole=Math.round(n/1048576),tail=n-whole*1048576
            if(!whole)return n+' B'
            return whole+' MiB'+(tail?(tail<0?' − ':' + ')+Math.abs(tail)+' B':'')
          }
          for (let i=0;i<5;i++) {
            await press(box.locator('.caps button').nth(i))
            for(let j=0;j<4;j++){
              await press(box.locator('.times button').nth(j))
              const name=i+'-'+j
              const [limit,rows,best]=cases.variants[name]
              const unit=j?'设备秒':'秒'
              const expected=rows.map(([space,cost,ok],k)=>[
                'ABC'[k]+' · '+[12,8,10][k]+' 秒结束',ok?'符合':'超出',
                space===0?'刚好放下':(space<0?'缺 ':'余 ')+bytes(Math.abs(space)),cost+' / '+limit+' '+unit])
              const actual=await box.evaluate(el=>[
                ...Array.from(el.querySelectorAll('.plan'),p=>Array.from(p.querySelectorAll('strong,b,span'),x=>x.textContent.trim())),
                el.querySelector('.result').textContent.trim(),
                ...Array.from(el.querySelectorAll('[aria-pressed=true]'),x=>x.textContent.trim())])
              expected.push(best?'符合条件且最早结束的是 '+best:'三种方案都超出预算',
                            ['15 MiB','15 MiB + 64 B','22 MiB','24 MiB','27 MiB'][i],limit+' '+unit)
              check(JSON.stringify(actual)===JSON.stringify(expected),[name,expected,actual])
              check(await box.evaluate(e=>Array.from(e.querySelectorAll('button,.kv,.result')).every(x=>x.scrollWidth<=x.clientWidth+1)),[width,px,name])
              record(name,actual)
              if (name===(px===17?'3-0':'0-0')) await capture(box,'budget'+px)
            }
          }
          const resume=main.locator('.resume-cursor')
          const controls=resume.locator('input')
          for(const i of [0,1,3,2]){
            for(let bit=0;bit<2;bit++){
              const el=controls.nth(bit)
              if(await el.isChecked()!==Boolean(i&(1<<bit))){
                if(touch)await press(resume.locator('label').nth(bit))
                else await el.press('Space')
              }
            }
            const got=await resume.evaluate(e=>Array.from(e.querySelectorAll('.step'),row=>[
              row.querySelector('.pair').textContent.trim(),...Array.from(row.querySelectorAll('dd'),x=>x.textContent.trim()),
              ...Array.from(row.querySelectorAll('.compare b'),x=>Number(x.textContent))]))
            const want=cases.scores[i].map(([[a,b],g,v,w],k)=>[
              a+'、'+b+' 号',String([4,2,4,0][a/2]),String(g),String(v),
              b===7?'已读完':(b+1)+' 号',w,k+3])
            check(JSON.stringify(got)===JSON.stringify(want),[i,got,want])
            record('resume',i,got)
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
