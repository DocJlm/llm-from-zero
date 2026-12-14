async page => {
  const { base, kind, work, targets, cases } = __CONFIG__
  const dest = base+'zh-cn/course/05-text-language/embedding'
  const prior = base+'zh-cn/course/08-data-pretraining/training-stability'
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
  const box=main.locator('.tied-tables')
  const heading=main.locator('#count-tied-tables')
  const choices=box.getByRole("button")
  const layout=()=>box.evaluate(el=>{
    const doc=document.documentElement
    const x=el.getBoundingClientRect()
    const items=[...el.querySelectorAll('button,.delta,.result,.kv,.measure,.legend,.shape,.note,.tools,[role=group]')]
    return doc.scrollWidth<=doc.clientWidth+1 && x.right<=innerWidth+1 && x.left>=-1 &&
      items.every(item=>item.scrollWidth<=item.clientWidth+1 && item.getBoundingClientRect().right<=x.right+1)
  })
  async function search({query,target}) {
    const expected=new URL(target,base).href
    await page.getByRole('button',{name:'搜索教程',exact:true}).click()
    const panel=page.locator('.VPLocalSearchBox')
    await panel.locator('input[type=search]').fill(query)
    const lead=panel.locator('a.result').first()
    await lead.waitFor({timeout:15000})
    const href=await lead.evaluate(el=>el.href)
    check(href===expected,{query,href,expected})
    await lead.click()
    await page.waitForURL(href)
    await page.waitForFunction(id=>{const y=document.querySelector('main #'+id)?.getBoundingClientRect().top
      return y>20&&y<innerHeight-20},href.split('#')[1])
    check(await main.locator('.katex').count()>0&&await main.locator('.katex-error').count()===0,'math')
    return query
  }
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:920})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await go(prior)
    const entry={width,queries:[await search(targets[0])],checked:[],shots:[]}
    entry.dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    entry.math=await main.locator('.katex').count()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).press('Enter')
    const saved=page.getByRole('button',{name:'已收藏',exact:true})
    await saved.waitFor()
    await heading.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-85,behavior:'instant'}))
    const current=()=>page.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('两个名字'))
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
      await page.waitForFunction(size=>getComputedStyle(document.querySelector('main .tied-tables')).fontSize===size+'px',px)
      const button=name=>box.getByRole('button',{name,exact:true})
      const reset=button('重来')
      check(await choices.count()===5,'buttons')
      const group={px,rows:[]}
      for(const r of cases){
        const size=button(r.size), tie=button(r.tie)
        await size.press('Enter')
        await tie.press('Space')
        check(await size.getAttribute('aria-pressed')==='true'&&await tie.getAttribute('aria-pressed')==='true',r)
        const row=await box.evaluate(el=>{
          const bars=[...el.querySelectorAll('.bar')].map(x=>({
            width:x.getBoundingClientRect().width,
            segments:[...x.children].map(i=>[i.className,i.getBoundingClientRect().width])}))
          return {bars,values:[...el.querySelectorAll('.measure b')].map(e=>e.textContent),
             formula:el.querySelector('.shape strong').textContent,delta:el.querySelector('.delta').textContent,
             note:el.querySelector('.note').textContent,
             inputs:[...el.querySelectorAll('button')].map(n=>n.getBoundingClientRect().height)}
        })
        check(row.formula===r.formula&&row.values[0]===r.named&&row.values[1]===r.unique,row)
        check(row.note.includes(r.note)&&row.delta===r.delta&&row.inputs.every(h=>h>=43.9),row)
        check(row.bars.length===2&&await layout(),[width,px,row])
        for(const [i,bar] of row.bars.entries()){
          const order=['input']
          if(!r.shared||i===0)order.push('output')
          if(r.extra)order.push('rest')
          if(r.shared&&i===1)order.push('saved')
          check(bar.segments.map(x=>x[0]).join()==order.join(),bar)
          for(const [label,w]of bar.segments){
            const ratio=label==='rest'?1-2*r.ratio:r.ratio
            check(Math.abs(w-bar.width*ratio)<1,[r,label,w,bar.width])
          }
        }
        group.rows.push({named:row.values[0],unique:row.values[1],bars:true})
        if(r.shared||r.extra) {
          await page.setViewportSize({width,height:1650})
          await box.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-135,behavior:'instant'}))
          await page.waitForTimeout(230)
          const file=kind+'-'+width+'-'+px+'-'+r.id+'.png'
          await box.screenshot({path:work+'/'+file,animations:'disabled'})
          entry.shots.push(file)
          await page.setViewportSize({width,height:920})
        }
      }
      entry.checked.push(group)
      await reset.press('Space')
      check(await button('四行小表').getAttribute('aria-pressed')==='true'&&
        await button('共用一张表').getAttribute('aria-pressed')==='true','reset')
      const detail=main.locator('details').filter({hasText:'能认出是哪一版吗'})
      await detail.locator('summary').press('Enter')
      check(await detail.evaluate(e=>e.open)&&await layout(),'details')
      await detail.locator('summary').press('Space')
      if(px===22){
        await settings.click()
        await page.getByRole('button',{name:'恢复默认',exact:true}).click()
        await settings.click()
      }
    }
    for(const [i,target]of targets.slice(1).entries()){
      entry.queries.push(await search(target))
      const table=main.locator('#'+target.target.split('#')[1]).locator('xpath=following::table[1]')
      const labels=i===0?['0.00001','NaN','0.0']:['4,456,448','18,153,472','5,603,328']
      const body=await table.innerText()
      check(labels.every(k=>body.includes(k)),body)
      check(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow')
    }
    results.push(entry)
  }
  return {results,errors}
}
