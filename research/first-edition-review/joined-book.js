async page => {
  const {origin, kind, work, searches, samples, root, downloads} = __CONFIG__
  const errors = [], runs = [], responses = new Set()
  const check = (v,label) => { if (!v) throw Error(JSON.stringify(label)) }
  page.on('pageerror',error=>errors.push(error.message.slice(0,160)))
  page.on('console',m=>{
    if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,170))
  })
  page.on('response',r=>{
    if (r.status()>=400) errors.push([r.status(),r.url().slice(0,200)])
    if (r.url().startsWith(origin+root+'assets/search/')) responses.add(r.url())
  })
  const absolute = path => origin + root + 'zh-cn/' + path
  const paper = 'papers/attention-all-you-need', lab = 'labs/graph-paths'
  const fits = () => page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)
  const hydrate = () => page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
  async function go(path){
    const r = await page.goto(absolute(path),{waitUntil:'domcontentloaded',timeout:40000})
    check(r.ok(),path)
    await hydrate()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    check(await fits(),path+' overflow')
  }
  async function visible(target,hash){
    await page.waitForURL(url=>decodeURIComponent(url.href)===target,{timeout:9000})
    await page.waitForFunction(id=>{
      const el = document.getElementById(id)
      const rect = el?.getBoundingClientRect()
      return rect && rect.bottom>25 && rect.top<innerHeight-20
    }, hash,{timeout:9500})
  }
  const main=page.locator('main')
  for (const width of [320,1280]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    const record={width,queries:[],visits:[],downloads:[],shots:[]}
    await go('')
    for (const item of searches) {
      const query = item.query, goal=origin+item.target
      await page.getByRole('button',{name:'搜索教程',exact:true}).click()
      const panel=page.locator('.VPLocalSearchBox')
      await panel.locator('input[type=search]').fill(query)
      const link=panel.locator('a.result').first()
      await page.waitForFunction(expected=>{
        const a=document.querySelector('.VPLocalSearchBox a.result')
        return a && decodeURIComponent(a.href)===expected
      },goal,{timeout:14500})
      await link.click()
      await visible(goal,item.target.split('#')[1])
      check(await fits(),query)
      record.queries.push(query)
    }
    // Check full-page responsive layout and hydration for every affected route.
    for (const path of samples) {
      await go(path)
      await main.locator('h1').first().waitFor()
      check(!await main.locator('.katex-error').count(),path+' math')
      record.visits.push(path)
    }
    record.dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    const shot=async(el,id)=>{
      const name=kind+'-joined-'+width+'-'+id+'.png'
      await el.evaluate(e=>window.scrollBy({top:e.getBoundingClientRect().top-123,behavior:'instant'}))
      await page.waitForTimeout(250)
      await page.screenshot({path:work+'/'+name})
      record.shots.push(name)
    }
    await go('course/06-transformer/multi-head')
    await main.locator('a[href$="/attention-all-you-need#head-budget"]').press('Enter')
    await visible(absolute(paper)+'#head-budget','head-budget')
    const calc=main.locator('.budgets')
    await calc.locator('.axes button').nth(1).press('Space')
    await calc.getByRole('button',{name:'16',exact:true}).press('Space')
    const totals=(await calc.innerText()).replaceAll(',','')
    check(['655360','36962304','1776','1488'].every(t=>totals.includes(t)),totals)
    record.formulas=await main.locator('math').count()
    check(record.formulas===33,'math count')
    await shot(calc,'heads')
    await go('course/15-applications/fusion-and-reranking')
    await main.locator('a[href$="/graph-paths#one-hop-more"]').press('Enter')
    await visible(absolute(lab)+'#one-hop-more','one-hop-more')
    const path=main.locator('.path-lab')
    const opt=path.locator('.options button')
    await opt.nth(1).press('Space')
    await opt.nth(3).press('Space')
    const result=path.locator('.result strong')
    check(await result.innerText()==='资料不足' && await path.locator('[data-path="01-05-06"]').count()===1,'more hops')
    await path.getByRole('checkbox').first().press('Space')
    check(await result.innerText()==='松木教室','filter')
    await shot(path,'path')
    // Persist two different pages and return to the exact section through the library.
    for (const route of [paper,lab]) {
      await go(route)
      await page.getByRole('button',{name:'收藏本篇',exact:true}).press('Enter')
      await page.getByRole('button',{name:'已收藏',exact:true}).waitFor()
    }
    const h=main.locator('#one-hop-more')
    await h.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-85,behavior:'instant'}))
    await page.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('多走一步'))
    await page.waitForTimeout(330)
    await go('reading')
    for(const route of [paper,lab]) {
      const a=main.locator('li.saved-item a[href$="/'+route+'"]')
      await a.waitFor()
    }
    const recent=main.locator('.reading-library ol a[href$="/'+lab+'"]')
    check((await recent.locator('xpath=..').innerText()).includes('多走一步'),'history section')
    await recent.press('Enter')
    await page.waitForURL(absolute(lab))
    await page.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('多走一步'))
    record.returned=await h.evaluate(el=>Math.round(el.getBoundingClientRect().top))
    check(Math.abs(record.returned-85)<7,record.returned)
    await go('reading')
    for (const route of [lab,paper]) {
      const li=main.locator('li.saved-item').filter({has:page.locator('a[href$="/'+route+'"]')})
      await li.locator('button').press('Enter')
      await li.waitFor({state:'detached'})
    }
    for(const item of downloads) {
      await go(item.route)
      const link=main.locator('a'+(item.file.startsWith('notices/')?'[download]':'')+'[href$="/'+item.file+'"]').first()
      const [save]=await Promise.all([page.waitForEvent('download',{timeout:12000}),link.press('Enter')])
      check(save.url()===origin+root+item.file && save.suggestedFilename()===item.name,item)
      const disk=kind+'-joined-'+width+'-'+item.name
      await save.saveAs(work+'/'+disk)
      check(!await save.failure(),disk)
      record.downloads.push(disk)
    }
    runs.push(record)
  }
  return {runs,errors,partsSeen:responses.size}
}
