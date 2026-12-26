async page=>{
  const cfg=__CONFIG__
  const base=cfg.base, destination=new URL(cfg.target,base).href
  const check=(ok,msg)=>{ if(!ok) throw Error(JSON.stringify(msg)) }
  const visits=[],errors=[],icons=[]
  page.on('pageerror',e=>errors.push(e.message.slice(0,160)))
  page.on('response',r=>{
    if(r.status()<400)return
    if(r.url()===new URL('/favicon.ico',base).href && r.status()===404)icons.push(404)
    else errors.push([r.status(),r.url().split('?')[0]])
  })
  page.on('console',m=>{
    if(m.type()!=='error'&&!/hydration.*mismatch/i.test(m.text()))return
    if(m.location().url!==new URL('/favicon.ico',base).href)errors.push(m.text().slice(0,140))
  })
  const main=page.locator('main'), panel=main.locator('.frame-ledger')
  const setup=page.getByRole('button',{name:'阅读设置',exact:true})
  const select=panel.locator('select').first(), toggle=panel.locator('.frame-compare button')
  const range=panel.locator('input[type=range]')
  async function inspect(id,samples,frames,positions,tail,start,end,group,filled){
    const state=await panel.evaluate(el=>{
      const get=s=>el.querySelector(s)
      return {id:get('select').value,samples:get('.frame-samples').textContent,totals:get('.frame-totals').textContent,
        group:get('input').value,max:get('input').max,range:get('.frame-range').textContent,
        bars:el.querySelectorAll('.frame-wave i').length,selected:el.querySelectorAll('.frame-wave i.selected').length,
        count:el.querySelectorAll('.frame-group span').length,filled:el.querySelectorAll('.frame-group .filled').length,
        compare:get('.frame-compare strong')?.textContent}
    })
    check(state.id===id&&state.samples.startsWith(samples+' 个采样点'),state)
    check(state.totals==='完整声学帧 '+frames+' 个，尾部剩 '+tail+' 点，预留输入位置 '+positions+' 个。',state)
    check(+state.max===positions&&+state.group===group&&state.range.includes('['+start+', '+end+')'),state)
    check(state.filled===filled&&state.count===8,state)
    if(id!=='length'){
      check(state.bars===96&&state.selected>0&&state.compare.startsWith((samples-15360)+' / 400'),state)
    }else check(!state.bars&&!state.compare,state)
    return [samples,frames,positions,tail,start,end,group,filled,state.selected]
  }
  for(const width of [320,1440]){
    await page.setViewportSize({width,height:960})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await page.goto('about:blank')
    const response=await page.goto(base+'zh-cn/resources/',{waitUntil:'domcontentloaded'})
    check(response.ok(),response.status())
    await setup.waitFor()
    await page.getByRole('button',{name:'搜索教程',exact:true}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill(cfg.query)
    await page.waitForFunction(url=>document.querySelector('.VPLocalSearchBox a.result')?.href===url,destination,{timeout:25000})
    await search.locator('a.result').first().click()
    await page.waitForURL(destination,{timeout:20000})
    await toggle.waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    const row={width,dark,layouts:[],presets:[]}
    check(dark===(width===320),row)
    check(await main.locator('audio,.katex-error').count()===0,'audio element or formula error')
    check(await main.locator('.katex').count()>=3,'formulas absent')
    const a=()=>inspect('a',15759,96,12,159,14080,15600,12,8)
    const b=()=>inspect('b',15760,97,13,0,15360,15760,13,1)
    for(const size of [17,22]){
      if(size===22){
        await setup.click()
        await page.getByRole('slider',{name:/字号/}).press('End')
        await setup.click()
      }
      await page.waitForFunction(size=>getComputedStyle(document.querySelector('.vp-doc p')).fontSize===size+'px',size)
      const before=await a()
      await toggle.press('Enter')
      const after=await b()
      await range.press('Home')
      await inspect('b',15760,97,13,0,0,1520,1,8)
      await panel.getByRole('button',{name:'查看最后一组'}).click()
      await b()
      await panel.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
      const layout=await panel.evaluate(el=>{
        const viewport=document.documentElement.clientWidth,doc=document.documentElement
        const overflow=[el,...el.querySelectorAll('button,.frame-group,.frame-group span,select,input,.frame-compare')].map(x=>{
          const rect=x.getBoundingClientRect()
          return Math.max(x.scrollWidth-x.clientWidth,rect.right-viewport,-rect.left)
        })
        return {page:doc.scrollWidth-viewport,max:Math.ceil(Math.max(...overflow))}
      })
      check(layout.max<=1&&layout.page<=1,layout)
      const visible=[]
      for(const control of [select,toggle,range,panel.locator('.frame-buttons button'),panel.locator('.frame-range')]){
        const state=await control.evaluate(el=>{
          el.scrollIntoView({block:'center',behavior:'instant'})
          const r=el.getBoundingClientRect()
          const hit=document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2)
          return {shown:el.contains(hit),top:Math.round(r.top),bottom:Math.round(r.bottom)}
        })
        check(state.shown&&state.top>=0&&state.bottom<=960,state)
        visible.push(state)
      }
      const shot='edge-'+width+'-'+size+'.png'
      const captureHeight=width===320&&size===22?1440:960
      if(captureHeight>960)await page.setViewportSize({width,height:captureHeight})
      await panel.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
      await panel.screenshot({path:cfg.out+'/'+shot,animations:'disabled'})
      if(captureHeight>960)await page.setViewportSize({width,height:960})
      await toggle.click()
      await a()
      row.layouts.push({size,before,after,...layout,checkedHeight:960,visible,captureHeight,shot})
    }
    await select.selectOption('length')
    const rate=panel.locator('select').nth(1), preset=panel.locator('select').nth(2)
    for(const hz of [16000,8000]){
      await rate.selectOption(String(hz))
      const w=hz/40,h=hz/100
      for(const [name,n,f,p,t] of [['before',w+8*h-1,8,1,h-1],['after',w+8*h,9,2,0],['first',w,1,1,0],['second',hz,98,13,h/2]]){
        await preset.selectOption(name)
        row.presets.push(await inspect('length',n,f,p,t,0,w+(Math.min(f,8)-1)*h,1,Math.min(f,8)))
        check((await range.isDisabled())===(p===1),'range availability')
      }
    }
    await select.selectOption('b')
    await b()
    await select.selectOption('a')
    await a()
    const questions=main.locator('details.check-question')
    check(await questions.count()===3,'number of questions')
    for(const [i,phrase] of ['共 400 个','还差 159 个','相同的帧数'].entries()){
      const q=questions.nth(i), summary=q.locator('summary')
      await summary.press('Enter')
      check((await q.innerText()).includes(phrase),phrase)
      await summary.press('Enter')
      check(!(await q.evaluate(n=>n.open)),'question close')
    }
    const url=new URL(cfg.package,base).href
    check((await main.locator('a').evaluateAll(a=>a.map(x=>x.href))).includes(url),'package link')
    row.download=await page.evaluate(async url=>{
      const response=await fetch(url)
      if(!response.ok)throw Error('ZIP '+response.status)
      const digest=await crypto.subtle.digest('SHA-256',await response.arrayBuffer())
      return Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('')
    },url)
    await setup.click()
    await page.getByRole('button',{name:'恢复默认',exact:true}).click()
    await page.keyboard.press('Escape')
    visits.push(row)
  }
  return {visits,errors,icons}
}
