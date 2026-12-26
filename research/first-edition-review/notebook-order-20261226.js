async page=>{
  const {base,out,kernel,zip}=__CHECK__
  const visits=[],pictures=[],errors=[],dialogs=[]
  const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(JSON.stringify({a,b}))}
  const require=(ok,info)=>{if(!ok)throw Error(JSON.stringify(info))}
  const target=base+'zh-cn/course/02-computer-python/notebooks-and-scripts'
  for(const width of [320,390,1280]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:910},colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(16000)
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,160))})
      p.on('pageerror',e=>errors.push(e.message.slice(0,160)))
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(0,128)])})
      await p.goto(base+'zh-cn/course/')
      const entry=p.locator('#filter-course')
      await entry.waitFor()
      await p.waitForTimeout(600)
      await entry.fill('210')
      const link=p.locator('.directory-chapter')
      await p.waitForFunction(()=>document.querySelectorAll('.directory-chapter').length===1)
      eq(await link.evaluate(a=>a.href),target)
      await link.press('Enter')
      await p.waitForURL(target)
      const panel=p.locator('.cell-lab')
      await panel.waitFor()
      await p.waitForTimeout(320)
      const code=await panel.locator('.cell-body code').allTextContents()
      eq(code,kernel.sources)
      const download=await p.locator('main a[href$="/notebook-state.zip"]').first().evaluate(async a=>{
        const r=await fetch(a.href)
        const bytes=await r.arrayBuffer()
        const hash=await crypto.subtle.digest('SHA-256',bytes)
        return [r.status,bytes.byteLength,Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')]
      })
      eq(download,[200,zip.bytes,zip.sha])
      const button=name=>panel.getByRole('button',{name,exact:true})
      const act=letter=>panel.locator('.cell-row button').nth('ABC'.indexOf(letter))
      const check=async order=>{
        const values=await panel.evaluate(e=>{
          const all=s=>[...e.querySelectorAll(s)]
          const cu=all('.cell-row')
          return {
            counts:cu.map(c=>Number(c.querySelector('.cell-count').textContent.replace(/\D/g,''))||null),
            display:cu.map(c=>c.querySelector('.cell-output b')?.textContent??null),
            marks:e.querySelector('.cell-status b').textContent,
            order:e.querySelector('.cell-trace strong').textContent.replace(/[^ABC]/g,''),
            result:e.querySelector('.cell-status > div:nth-child(2)').textContent
          }
        })
        const expected=kernel.measurements[order]
        eq(values.counts,expected.counts)
        eq(values.display,expected.display)
        eq(JSON.parse(values.marks),expected.marks)
        eq(values.order,order)
        if(order==='ABCB')require(/4 项.*3 项/.test(values.result),values)
      }
      for(const size of [17,22]){
        if(size===22){
          const controls=p.getByRole('button',{name:'阅读设置',exact:true})
          await controls.click()
          await p.getByRole('slider',{name:/字号/}).press('End')
          await controls.click()
        }
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',size)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
        for(const order of Object.keys(kernel.measurements)){
          await button('清空重来').press('Space')
          eq(await panel.locator('.cell-status b').innerText(),'尚未定义')
          for(const [index,key] of [...order].entries()){
            const b=act(key)
            if(index%2)await b.click()
            else await b.press('Enter')
          }
          await check(order)
          visits.push([width,size,order])
        }
        for(const order of ['ABC','ACBC','ABBC']){
          await button(order).press('Enter')
          await check(order)
        }
        const answer=p.locator('main details').filter({hasText:'两个页面都留下了'}).first()
        await answer.locator('summary').press('Enter')
        require(await answer.evaluate(el=>el.open&&el.innerText.includes('34 除以 4')),'solution')
        await answer.locator('summary').press('Space')
        const metrics=await panel.evaluate(box=>{
          const all=s=>[...box.querySelectorAll(s)]
          const checked=[box,...all('.cell-controls, .cell-row, .cell-line, .cell-trace, .cell-status, code, button')]
          return {
            width:box.clientWidth,height:Math.ceil(box.getBoundingClientRect().height),
            outside:document.documentElement.scrollWidth-innerWidth,
            overflow:Math.max(...checked.map(e=>e.scrollWidth-e.clientWidth)),
            touch:Math.min(...all('button').map(e=>e.getBoundingClientRect().height)),
            wrapped:all('code').map(e=>Math.round(e.getBoundingClientRect().height/parseFloat(getComputedStyle(e).lineHeight))),
            numbers:all('.cell-count').map(e=>Math.round(e.getBoundingClientRect().height/parseFloat(getComputedStyle(e).lineHeight)))
          }
        })
        await p.setViewportSize({width,height:Math.max(metrics.height+320,1150)})
        await panel.evaluate(box=>box.scrollIntoView({block:'center',behavior:'instant'}))
        const file='cells-'+width+'-'+size+'.png'
        await panel.screenshot({path:out+'/'+file,animations:'disabled'})
        await p.setViewportSize({width,height:910})
        require(metrics.outside<=1&&metrics.overflow<=1&&metrics.touch>=43&&metrics.numbers.every(n=>n===1),metrics)
        pictures.push({width,size,file,metrics,download})
      }
      await p.locator('main a[href$="#field-order"]').first().click()
      await p.locator('#field-order').waitFor()
      require(await p.locator('main').innerText().then(v=>v.includes('[10, 8]')),'mapping')
      await p.goto(base+'zh-cn/course/02-computer-python/classes-and-objects#old-object')
      await p.locator('#old-object').waitFor()
      const origin=await p.evaluate(()=>performance.timeOrigin)
      await p.locator('main a[href$="#last-run"]').first().click()
      await p.waitForURL(target+'#last-run')
      await p.waitForFunction(()=>{const t=document.querySelector('#last-run')?.getBoundingClientRect().top;return t>=0&&t<innerHeight/2})
      await check('ABC')
      eq(await p.evaluate(()=>performance.timeOrigin),origin)
      await p.getByRole('button',{name:'搜索教程',exact:true}).click()
      const search=p.locator('.VPLocalSearchBox')
      await search.locator('input[type=search]').fill('最后一次编号相同')
      await p.waitForFunction(t=>document.querySelector('.VPLocalSearchBox a.result')?.href===t,target+'#last-run',{timeout:30000})
      await p.keyboard.press('Escape')
      dialogs.push({width,top:true,returned:true})
    }finally{await ctx.close()}
  }
  return {visits,pictures,errors,dialogs}
}
