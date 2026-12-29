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
          const box=main.locator('.quantized-output')
          for(const [k,r] of Object.entries(cases.variants)){
            const [i,j]=k.split('-').map(Number)
            await press(box.locator('.picks button').nth(i))
            await press(box.locator('.rows button').nth(j))
            const got=await box.evaluate(el=>[
              ...Array.from(el.querySelectorAll('[aria-pressed=true]'),v=>v.innerText),
              ...Array.from(el.querySelectorAll('[role=status]>.kv b'),v=>v.textContent),
              ...Array.from(el.querySelectorAll('.path'),b=>[
                b.querySelector('span').textContent,
                Array.from(b.querySelectorAll('.terms b'),v=>Number(v.textContent)),
                ...Array.from(b.querySelectorAll('.kv b'),v=>v.textContent)])])
            const want=[['全 1','首减三','新增反例'][i],'第 '+(j+1)+' 行','['+r.input.join(', ')+']',r.original,
                ...r.paths.map(p=>['尺度 '+p.step,p.terms,p.error,p.output])]
            check(JSON.stringify(got)===JSON.stringify(want),[k,got,want])
            check(await box.evaluate(el=>Array.from(el.querySelectorAll('button,.kv,.terms b')).every(x=>x.scrollWidth<=x.clientWidth+1)),[width,px,k])
            record('matrix',k,got)
            if(k===(px===17?'2-0':'1-0'))await capture(box,'compare'+px)
          }
          const ranges=main.locator('.scale-range')
          for(const r of cases.scores.scales){
            await ranges.locator('select').selectOption(String(r.power))
            const got=await ranges.evaluate(el=>Array.from(el.querySelectorAll('.path'),path=>[
              path.querySelector('.multiplier').textContent,Array.from(path.querySelectorAll('.codes b'),v=>Number(v.innerText)),
              Number(path.querySelector('.decoded').textContent)]))
            const expected=[r.binary16,r.binary32].map(v=>[v.multiplier==='inf'?'＋∞（溢出）':String(v.multiplier),v.codes,v.decoded[0]])
            check(JSON.stringify(got)===JSON.stringify(expected),[got,expected])
            record('scale',r.power,got)
          }
          const acc=main.locator('.sum-codes')
          for(const [k,expected] of Object.entries(cases.scores.sums)){
            const [i,b,rev]=k.split('-').map(Number)
            if(b===8&&!rev)await press(acc.locator('.examples button').nth(i))
            if(!rev)await acc.locator('select').selectOption(String(b))
            const checkbox=acc.locator('input')
            if(await checkbox.isChecked()!==Boolean(rev)){
              if(touch)await press(checkbox)
              else await checkbox.press('Space')
            }
            const got=await acc.evaluate(el=>Array.from(el.querySelectorAll('li'),x=>[
              Number(x.querySelector('.step span').textContent.split(' ')[1]),Number(x.querySelector('.step span b').textContent),
              ...Array.from(x.querySelectorAll('dd'),d=>Number(d.textContent))]))
            check(JSON.stringify(got)===JSON.stringify(expected),[i,b,rev,got,expected])
            const first=expected.findIndex(row=>row[2]>=2**(b-1)||row[2]<-(2**(b-1)))+1
            const status=await acc.getByRole('status').innerText()
            check(status.includes(first?'第 '+first+' 步首次越界':'五步都在范围内')&&expected[4].slice(2).every(x=>status.includes(String(x/16))),[k,status])
            record('sum',k,got)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes(url.includes('numeric-steps')?'14.7 KB':'222.7 KB'),[url,label])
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
