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
          const question=main.locator('details summary').filter({hasText:'查看解答'}).last()
          await press(question)
          check(await question.evaluate(e=>e.parentElement.open)===(px===17),id)
          record('exercise',px===17)
          if(id===906){
            const box=main.locator('.hybrid-paths')
            const slider=box.getByRole('slider')
            const combo=box.getByRole('combobox')
            for (const [idx,row] of cases.variants.entries()) {
              await combo.selectOption({index:idx})
              for (let t=0;t<7;t++){
                await slider.fill(String(t))
                const state=await box.evaluate(e=>{
                  const all=s=>[...e.querySelectorAll(s)]
                  return {
                    keys:all('.cells').map(group=>[...group.querySelectorAll('.on')].map(a=>Number(a.innerText))),
                    summary:e.querySelector('.summary').innerText,
                    gradient:e.querySelector('b').innerText,
                    info:e.querySelector('small').innerText,
                    toggles:all('input[type=checkbox]').length,
                    min:Math.min(...all('select,input[type=range]').map(x=>x.getBoundingClientRect().height)),
                    overflow:Math.max(e.scrollWidth-e.clientWidth,...all('.cells').map(k=>k.scrollWidth-k.clientWidth))
                  }
                })
                check(state.overflow<=1&&state.min>=44&&state.keys.length===row.pattern.length,state)
                let qs=[t]
                for(const [i,kind] of [...row.pattern].reverse().entries()){
                  const split=row.group==='isolated'||(row.group==='leaking_global'&&kind==='L')
                  const keys=Array.from({length:t+1},(_,j)=>j).filter(j=>
                    qs.some(q=>j<=q&&(kind==='G'||q-j<=2)&&(!split||(j<3)===(q<3))))
                  check(String(keys)===String(state.keys[i]),[row.pattern,t,i,state])
                  qs=keys
                }
                check(qs.includes(0)===(row.gradient[t][0]>0),state)
                check(state.summary.includes('输出 '+t)&&state.summary.endsWith(qs.includes(0)?'可达':'无路径'),state)
                check(state.gradient===row.gradient[t][0].toFixed(6)&&state.info.includes(row.bytes+' 字节'),state)
                const control=row.pattern==='GL'&&row.group==='single'&&t===6
                check(state.toggles===Number(control),state)
                record(idx,t,qs.join(''),state.gradient)
                if(t===6&&row.group==='leaking_global'&&px===17) await capture(box,'leak')
                if(control){
                  const toggle=box.getByRole('checkbox')
                  if(touch) await toggle.tap()
                  else await toggle.press('Space')
                  check(await toggle.isChecked()&&await box.locator('b').innerText()==='0.000000','control')
                  check(await box.locator('.summary').innerText()===state.summary,'changed path')
                  record('zero')
                  if(px===22) await capture(box,'zero')
                }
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
          check(label.includes('504.8 KB'),[url,label])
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
