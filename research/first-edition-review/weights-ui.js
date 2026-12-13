async page => {
  const { base, kind, work, query, cases } = __CONFIG__
  const dest = base+'zh-cn/course/14-evaluation-reliability/designing-task-evaluation'
  const prior = base+'zh-cn/course/15-applications/retrieval-grounded-answers'
  const results=[], errors=[]
  const check=(ok,why)=>{if(!ok)throw Error(JSON.stringify(why))}
  page.on('pageerror',e=>errors.push(e.message.slice(0,180)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,180))})
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  async function go(url){
    const resp=await page.goto(url,{waitUntil:'domcontentloaded'})
    check(resp.ok(),url)
    await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
  }
  const main=page.locator('main')
  const box=main.locator('.paper-weights')
  const heading=main.locator('#task-weights')
  const choices=box.getByRole("button")
  const layout=()=>box.evaluate(el=>{
    const doc=document.documentElement
    const x=el.getBoundingClientRect()
    const items=[...el.querySelectorAll('button,.kv,.quiet,.presets,.paper,.control,.toggle,.scores,.axis,.track,.kv strong,.result,[role=group]')]
    return doc.scrollWidth<=doc.clientWidth+1 && x.right<=innerWidth+1 && x.left>=-1 &&
      items.every(item=>item.scrollWidth<=item.clientWidth+1 && item.getBoundingClientRect().right<=x.right+1)
  })
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:920})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await go(prior)
    const priorMath=await main.locator('.katex').count()
    check(priorMath>0&&await main.locator('.katex-error').count()===0,'prior math')
    await page.getByRole('button',{name:'搜索教程',exact:true}).click()
    const panel=page.locator('.VPLocalSearchBox')
    await panel.locator('input[type=search]').fill(query)
    const lead=panel.locator('a.result').first()
    await lead.waitFor({timeout:12000})
    const href=await lead.evaluate(el=>el.href)
    check(href===dest+'#task-weights',href)
    await lead.click()
    await page.waitForURL(href)
    await page.waitForFunction(()=>{const y=document.querySelector('main #task-weights')?.getBoundingClientRect().top
      return y>20&&y<innerHeight-20})
    const entry={width,priorMath,rank:1,checked:[],shots:[]}
    entry.dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    entry.math=await main.locator('.katex').count()
    check(entry.math>0&&await main.locator('.katex-error').count()===0,'math')
    await page.getByRole('button',{name:'收藏本篇',exact:true}).press('Enter')
    const saved=page.getByRole('button',{name:'已收藏',exact:true})
    await saved.waitFor()
    await heading.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-85,behavior:'instant'}))
    const current=()=>page.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('十二道题没变'))
    await current()
    await page.waitForTimeout(420)
    await go(prior)
    await go(dest)
    await current()
    entry.returnTo=await heading.evaluate(el=>Math.round(el.getBoundingClientRect().top))
    check(Math.abs(entry.returnTo-85)<6&&await saved.getAttribute('aria-pressed')==='true',entry)
    await saved.press('Enter')
    const settings=page.getByRole('button',{name:'阅读设置',exact:true})
    for(const px of [17,22]){
      if(px===22) {
        await settings.click()
        await page.locator('#reading-preferences input[type=range]').first().press('End')
        await settings.click()
      }
      await page.waitForFunction(size=>getComputedStyle(document.querySelector('main .paper-weights')).fontSize===size+'px',px)
      check(await choices.count()===3,'presets')
      const slider=box.getByRole('slider',{name:'T1 直接问答的权重'})
      const missing=box.getByRole('checkbox')
      if (await missing.isChecked()) await missing.press('Space')
      for (const [i,value] of [20,24,30].entries()){
        await choices.nth(i).press(i===1?'Enter':'Space')
        check(await slider.inputValue()===String(value),'preset '+i)
      }
      for(const c of cases){
        if(c.tick===0 && c.missing) await missing.press('Space')
        await slider.press(c.tick ? 'ArrowRight' : 'Home')
        const state=await box.evaluate(el=>{
          const text=s=>el.querySelector(s).textContent.trim()
          const slider=el.querySelector('input[type=range]')
          const papers=[...el.querySelectorAll('.paper')]
          return {
            weights:[text('.control strong'),text('#other-shares b')],
            value:slider.getAttribute('aria-valuetext'),
            missing:el.querySelector('input[type=checkbox]').checked,
            tick:Number(slider.value),
            labels:papers.map(p=>p.querySelector('.kv strong').textContent.trim()),
            bounds:papers.map(p=>[...p.querySelectorAll('.track span')].map(
              s=>s.getBoundingClientRect().width / p.querySelector('.track').getBoundingClientRect().width)),
            verdict:text('.result b'),
            pressed:[...el.querySelectorAll('button')].map(b=>b.getAttribute('aria-pressed')==='true')
          }
        })
        const equal=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
        check(state.tick===c.tick && state.missing===c.missing && state.value===c.weights[0] &&
          equal(state.weights,c.weights) && equal(state.labels,c.labels) && state.verdict===c.verdict &&
          equal(state.pressed,[20,24,30].map(t=>t===c.tick)) &&
          state.bounds.every((row,i)=>row.every((x,j)=>Math.abs(x-c.bounds[i][j])<.001)) &&
          await layout(),{width,px,state,c})
      }
      await choices.nth(px===17?1:2).click()
      if(px===17) await missing.click()
      check(await missing.isChecked()===(px===22),'toggle')
      const question=main.locator('details').filter({hasText:'如果 T3 未测，还能判断谁领先吗'})
      await question.locator('summary').press('Enter')
      check(await question.evaluate(el=>el.open)&&await layout(),'open')
      await question.locator('summary').press('Space')
      check(!await question.evaluate(el=>el.open),'close')
      entry.checked.push({px,states:cases.length})
      await page.setViewportSize({width,height:1900})
      await box.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-128,behavior:'instant'}))
      await page.waitForTimeout(200)
      const file=kind+'-'+width+'-'+px+'.png'
      await box.screenshot({path:work+'/'+file,animations:'disabled'})
      entry.shots.push(file)
      await page.setViewportSize({width,height:920})
      if(px===22){
        await settings.click()
        await page.getByRole('button',{name:'恢复默认',exact:true}).click()
        await settings.click()
      }
    }
    results.push(entry)
  }
  return {results,errors}
}
