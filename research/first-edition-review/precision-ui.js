async page => {
  const { base, kind, work, query, cases } = __CONFIG__
  const dest = base+'zh-cn/course/15-applications/retrieval-answer-evaluation'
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
  const box=main.locator('.precision')
  const heading=main.locator('#average-precision')
  const reset=box.getByRole('button',{name:'恢复 H01'})
  const sets=box.getByRole('group')
  const selected=(group,n)=>sets.nth(group).getByRole('button',{name:String(n),exact:true})
  const layout=()=>box.evaluate(el=>{
    const doc=document.documentElement
    const x=el.getBoundingClientRect()
    const items=[...el.querySelectorAll('button,.entry,.sum,.compare,.totals,[role=group],.amount')]
    return doc.scrollWidth<=doc.clientWidth+1 && x.right<=innerWidth+1 && x.left>=-1 &&
      items.every(item=>item.scrollWidth<=item.clientWidth+1 && item.getBoundingClientRect().right<=x.right+1)
  })
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:920})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await go(prior)
    await page.getByRole('button',{name:'搜索教程',exact:true}).click()
    const panel=page.locator('.VPLocalSearchBox')
    await panel.locator('input[type=search]').fill(query)
    const lead=panel.locator('a.result').first()
    await lead.waitFor({timeout:12000})
    const href=await lead.evaluate(el=>el.href)
    check(href===dest+'#average-precision',href)
    await lead.click()
    await page.waitForURL(href)
    await page.waitForFunction(()=>{const y=document.querySelector('main #average-precision')?.getBoundingClientRect().top
      return y>20&&y<innerHeight-20})
    const entry={width,rank:1,checked:[],shots:[]}
    entry.dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    entry.math=await main.locator('.katex').count()
    check(entry.math>0&&await main.locator('.katex-error').count()===0,'math')
    await page.getByRole('button',{name:'收藏本篇',exact:true}).press('Enter')
    const saved=page.getByRole('button',{name:'已收藏',exact:true})
    await saved.waitFor()
    await heading.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-85,behavior:'instant'}))
    const current=()=>page.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('平均精度为什么'))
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
      await page.waitForFunction(size=>getComputedStyle(document.querySelector('main .precision')).fontSize===size+'px',px)
      for(const {d,k,order,gains,ap,rr,p,map} of cases){
        await selected(0,d).press('Enter')
        await selected(1,k).press('Space')
        const read=await box.evaluate(el=>({
          active:[...el.querySelectorAll('[aria-pressed=true]')].map(b=>Number(b.innerText)),
          ranking:[...el.querySelectorAll('.entry strong')].map(b=>b.innerText).join(''),
          values:[...el.querySelectorAll('.entry:not(.quiet)')].map(b=>b.lastElementChild.textContent.trim()),
          compare:[...el.querySelectorAll('.compare b')].map(b=>b.innerText),
          ap:el.querySelector('.sum strong').innerText,
          map:el.querySelector('.totals > :last-child strong').innerText
        }))
        check(await layout()&&read.active.join()===[d,k].join()&&read.ranking===order&&read.values.join()===gains.join()
          &&read.compare.join()===[p,rr].join()&&read.ap==='= '+ap&&read.map===map,{width,px,d,k,read,gains})
      }
      await reset.click()
      check(await box.locator('.sum strong').innerText()==='= 7/18','reset')
      entry.checked.push({px,states:cases.length})
      await page.setViewportSize({width,height:1600})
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
