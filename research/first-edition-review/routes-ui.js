async page => {
  const { base, kind, work, targets, cases } = __CONFIG__
  const dest = base+'zh-cn/labs/graph-paths'
  const prior = base+'zh-cn/course/15-applications/retrieval-answer-evaluation'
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
  const box=main.locator('.borrow')
  const heading=main.locator('#same-procedure')
  const choices=box.getByRole("button")
  const layout=()=>box.evaluate(el=>{
    const doc=document.documentElement
    const x=el.getBoundingClientRect()
    const items=[...el.querySelectorAll('button,.result,.board,.pair,.headings,.tools,[role=group]')]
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
    check((target.endsWith('same-procedure') || await main.locator('.katex').count()>0)&&await main.locator('.katex-error').count()===0,'math')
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
    const current=()=>page.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('每一步都有出处'))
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
      await page.waitForFunction(size=>getComputedStyle(document.querySelector('main .borrow')).fontSize===size+'px',px)
      const button=name=>box.getByRole('button',{name,exact:true})
      const reset=button('还原')
      check(await choices.count()===9,'button count')
      const rows=[]
      for(const c of cases){
        await button(c.strict?'还要同一流程':'只看步号').press('Enter')
        for (let i=0; i<3; ++i) {
          const pick=box.locator('.picks').nth(i).getByRole('button').nth(Number(c.steps[i]))
          if(i===1) await pick.click()
          else await pick.press('Space')
        }
        const row=await box.evaluate(el=>({
          status:el.querySelector('[role=status]').innerText,
          selected:[...el.querySelectorAll('.picks button[aria-pressed=true]')].map(b=>b.innerText.replace(/^\s*\d\s*/,'').trim()),
          label:el.querySelector('.rules button[aria-pressed=true]').innerText,
          edges:el.querySelectorAll('svg line:not(.chosen)').length,
          chosen:[...el.querySelectorAll('svg .chosen')].map(n=>[+n.getAttribute('x1'),+n.getAttribute('x2')]),
          height:Math.min(...[...el.querySelectorAll('button')].map(b=>b.getBoundingClientRect().height))
        }))
        check(row.height>=43.9&&await layout(),[width,px,c,row])
        check(row.status.includes(c.diagnosis)&&row.status.includes(c.outcome),[c,row])
        check(row.selected.join('|')===c.labels.join('|')&&row.label===c.rule,[c,row])
        check(row.edges===c.edges&&JSON.stringify(row.chosen)===JSON.stringify(c.active),[c,row])
        rows.push([c.strict,c.steps,row.edges,row.chosen.length])
        if(c.steps==='010'||(c.strict&&c.steps==='000')){
          await page.setViewportSize({width,height:1650})
          await box.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-135,behavior:'instant'}))
          await page.waitForTimeout(230)
          const file=kind+'-'+width+'-'+px+'-'+(c.strict?'strict':'number')+'-'+c.steps+'.png'
          await box.screenshot({path:work+'/'+file,animations:'disabled'})
          entry.shots.push(file)
          await page.setViewportSize({width,height:920})
        }
      }
      entry.checked.push({px,rows})
      await reset.press('Space')
      check(await button('只看步号').getAttribute('aria-pressed')==='true'&&
        (await box.getByRole('status').innerText()).includes('第 2、3 步'),'reset')
      const detail=main.locator('details').filter({hasText:'如果两栏都写到第五步'})
      await detail.locator('summary').press('Enter')
      check(await detail.evaluate(e=>e.open)&&await layout()&&(await detail.innerText()).includes('30 条'),'details')
      await detail.locator('summary').press('Space')
      if(px===22){
        await settings.click()
        await page.getByRole('button',{name:'恢复默认',exact:true}).click()
        await settings.click()
      }
    }
    for(const [i,target]of targets.slice(1).entries()){
      entry.queries.push(await search(target))
      const labels=i===0?['前两张','前三张','前四张']:['local_wave_partial_kernel','dim3(grid)','dim3(1)']
      const body=await main.innerText()
      check(labels.every(k=>body.includes(k)),labels)
      const detail=main.locator('details').filter({hasText:i===0?'把正文擦掉再评一次':'跟踪里还包含一次预先校验'})
      await detail.locator('summary').press('Enter')
      check(await detail.evaluate(e=>e.open)&&(await detail.innerText()).includes(i===0?'依然命中':'12 次'),'second details')
      check(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow')
    }
    results.push(entry)
  }
  return {results,errors}
}
