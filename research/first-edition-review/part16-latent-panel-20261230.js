async page=>{
  const {base,folder,table,code,archive}=__CONFIG__
  const checks=[],errors=[],links=[]
  const require=(ok,key)=>{if(!ok)throw Error(JSON.stringify(key).slice(0,370))}
  for(const width of [320,1280]){
    const context=await page.context().browser().newContext({viewport:{width,height:940},hasTouch:width===320,locale:'zh-CN',reducedMotion:'reduce'})
    try {
      const p=await context.newPage()
      p.setDefaultTimeout(8000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,170)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,150))})
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(base.length)])})
      require((await p.goto(base,{waitUntil:'networkidle'})).ok(),base)
      const panel=p.locator('main .denoising-diagnostics')
      const select=async (i,value)=>panel.locator('select').nth(i).selectOption(String(value))
      const summary=panel.locator('summary')
      await summary.scrollIntoViewIfNeeded()
      if(width===320)await summary.tap()
      else await summary.press('Enter')
      const file=panel.locator('a[download]')
      const link=p.locator('main a[href*=".zip"]')
      const read=async el=>el.evaluate(async a=>{
        const response=await fetch(a.href)
        const data=await response.arrayBuffer()
        return [a.download,data.byteLength,Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),n=>n.toString(16).padStart(2,'0')).join('')]
      })
      for(const [el,expected] of [[file,code],[link,archive]]){
        const r=await read(el)
        require(r[1]===expected.bytes&&r[2]===expected.sha256&&(!expected.file||r[0]===expected.file),r)
        links.push([width,...r])
      }
      for(const px of [17,22]){
        await p.emulateMedia({colorScheme:px===17?'light':'dark'})
        await p.waitForFunction(n=>document.documentElement.classList.contains('dark')===(n===22),px)
        await p.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),px)
        for(const [split,group] of Object.entries(table)){
          await select(0,split)
          await panel.locator('img').evaluate(i=>i.decode())
          for(const [route,v] of Object.entries(group)){
            await select(1,route)
            const cmd=await panel.locator('pre code').textContent()
            require(cmd==='python -B -X utf8 labs/109-latent-image-generation/b_saved_diagnostics.py --route '+route+' --out my-evaluation/DE-'+route+'-101',cmd)
            const vals=await panel.locator('tbody tr,tfoot tr').evaluateAll(tr=>tr.map(el=>[...el.querySelectorAll('td')].map(c=>c.textContent)))
            const expected=[...v.rows,v.means].map(r=>['zero','raw_given','raw_null','ema_given','ema_null'].map(k=>r[k].toFixed(5)))
            require(JSON.stringify(vals)===JSON.stringify(expected),[split,route])
            for(const [idx,t] of v.times.entries()){
              await select(2,t)
              if(width===320&&idx===0){
                const checked=await panel.locator('table').evaluate(el=>{
                  const col=el.querySelector('tbody th'),a=col.getBoundingClientRect().x
                  el.scrollLeft=el.scrollWidth
                  const end=el.querySelector('tbody td:last-child').getBoundingClientRect().right
                  const ok=el.scrollLeft>0&&Math.abs(col.getBoundingClientRect().x-a)<2&&end<=el.getBoundingClientRect().right+2
                  el.scrollLeft=0
                  return ok
                })
                require(checked,['scroll',width,px])
              }
              require((await panel.locator('tr.current th').innerText())===String(t),t)
              const row=v.rows[idx],gain=row.ema_null-row.ema_given
              const [values,conclusion,keys,overflow]=await panel.evaluate(el=>[
                [...el.querySelectorAll('.arithmetic span,.arithmetic b')].map(e=>e.textContent),
                el.querySelector('.interpretation').innerText,
                [...el.querySelectorAll('.rerun p:last-child code')].map(e=>e.textContent),
                Math.max(document.documentElement.scrollWidth-innerWidth,el.scrollWidth-el.clientWidth)])
              const actual=[row.ema_null,row.ema_given,gain].map(n=>n.toFixed(7))
              require(JSON.stringify(values)===JSON.stringify(actual)&&keys.includes(split)&&keys.includes(String(t))&&
                conclusion.includes(v.n+' 张图')&&conclusion.includes(gain>0?'更低':gain<0?'更高':'相同')&&overflow<=1,[width,px,values,actual,conclusion,keys,overflow])
              checks.push([width,px,split,route,t,values[2]])
              if(split==='dev'&&route==='KL'&&t===(px===17?64:1)){
                const h=Math.ceil((await panel.boundingBox()).height)+260
                await p.setViewportSize({width,height:h})
                await panel.screenshot({path:folder+'/comparison-'+width+'-'+px+'.png',animations:'disabled'})
                await p.setViewportSize({width,height:940})
              }
            }
          }
        }
      }
    }finally{await context.close()}
  }
  return {checks,links,errors}
}
