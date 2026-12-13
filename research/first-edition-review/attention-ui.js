async page => {
  const {base, kind, work, searches, routes, cases, snippet} = __CONFIG__
  const path = 'zh-cn/papers/attention-all-you-need'
  const target = base + path
  const errors = [], observations = []
  const check = (ok, context) => { if (!ok) throw Error(JSON.stringify(context)) }
  page.on('pageerror', e => errors.push(e.message.slice(0,200)))
  page.on('console', m => {
    if (m.type() === 'error' || /hydration.*mismatch/i.test(m.text())) errors.push(m.text().slice(0,200))
  })
  page.on('response', res => { if (res.status() >= 400) errors.push([res.status(),res.url()]) })
  await page.addInitScript(() => {
    const writes = []
    Object.defineProperty(window,'__paperCopy',{value:writes})
    Object.defineProperty(navigator,'clipboard',{value:{writeText:async s => writes.push(String(s))}})
  })
  const doc = page.locator('main')
  const widget = doc.locator('.budgets')
  const go = async url => {
    const r = await page.goto(url,{waitUntil:'domcontentloaded',timeout:45000})
    check(r.ok(),url)
    await page.waitForFunction(() => !!document.querySelector('#app')?.__vue_app__)
    await page.evaluate(() => document.fonts.ready.then(() => true))
  }
  const fits = async () => page.evaluate(() => {
    const d = document.documentElement
    const box = document.querySelector('main .budgets')
    const bad = [...(box?.querySelectorAll('button,.kv,.track') || [])].filter(x =>
      x.scrollWidth > x.clientWidth+1 || x.getBoundingClientRect().right > d.clientWidth+1)
    return d.scrollWidth <= d.clientWidth+1 && !bad.length
  })
  for (const width of [320,1280]) {
    const data = {width, routes:[], ranks:[], picks:0}
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:width === 320 ? 'dark' : 'light',reducedMotion:'reduce'})
    for (const [source,hash] of routes) {
      await go(base+source)
      check(await fits(),source)
      const anchor = hash ? doc.locator('a[href$="/papers/attention-all-you-need'+hash+'"]').first()
        : doc.locator('a[href="./attention-all-you-need"]')
      await anchor.focus()
      await anchor.press('Enter')
      await page.waitForURL(target+hash,{timeout:8500})
      await widget.waitFor({state:'attached'})
      if (hash) await page.waitForFunction(sel => {
        const y = document.querySelector('main '+sel)?.getBoundingClientRect().top
        return y>20 && y<innerHeight-20
      },hash,{timeout:7500})
      data.routes.push(source)
    }
    await go(target)
    const save = page.getByRole('button',{name:'收藏本篇',exact:true})
    const saved = page.getByRole('button',{name:'已收藏',exact:true})
    await save.press('Enter')
    check(await saved.getAttribute('aria-pressed')==='true','save paper')
    const heading = doc.locator('#ffn-width')
    const place = () => heading.evaluate(el=>Math.round(el.getBoundingClientRect().top))
    await heading.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-85,behavior:'instant'}))
    const progress = page.locator('.reading-progress')
    await page.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('哪一个能解释参数差'))
    await page.waitForTimeout(350)
    const before = await place()
    await go(base+'zh-cn/papers/')
    await go(target)
    await page.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('哪一个能解释参数差'))
    const after = await place()
    check(Math.abs(before-after)<6 && Math.abs(before-85)<3,[width,before,after])
    check(await saved.getAttribute('aria-pressed')==='true','saved after return')
    data.returned = {before,after,progress:await progress.getAttribute('title')}
    await saved.press('Space')
    check(await save.getAttribute('aria-pressed')==='false','remove paper')
    check(await fits(),width)
    data.dark = await page.evaluate(() => document.documentElement.classList.contains('dark'))
    data.math = await doc.locator('math').count()
    check(data.math >= 16 && !(await doc.locator('.katex-error').count()),data)
    check((await doc.locator('h2').count())>=6,'headings')
    const rows = doc.locator('details').filter({has:page.locator('summary')})
    for (const txt of ['译文改成五格','剩下的约两千万','困惑度更小','论文附录里']) {
      const row = rows.filter({hasText:txt})
      const summary = row.locator('summary')
      await summary.press('Enter')
      check(await row.evaluate(d => d.open && d.innerText.length>85),txt)
      check(await fits(),txt)
      await summary.press('Space')
      check(!await row.evaluate(d => d.open),txt)
    }
    const screenshot = async suffix => {
      // Capture the entire control below the sticky navigation. Other checks use height 900.
      if (width===320) await page.setViewportSize({width,height:1180})
      await widget.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-145,behavior:'instant'}))
      await page.waitForTimeout(250)
      check(await widget.evaluate(el=>{
        const r=el.getBoundingClientRect()
        return r.top>110 && r.bottom<innerHeight && el.contains(document.elementFromPoint(r.left+10,r.top+24))
      }),'widget framing')
      await widget.screenshot({path:work+'/'+kind+'-'+width+'-'+suffix+'.png',animations:'disabled'})
      if (width===320) await page.setViewportSize({width,height:900})
    }
    const read = () => widget.locator('[aria-live]').innerText()
    const press = async button => {
      await button.focus()
      await button.press('Space')
      check(await button.getAttribute('aria-pressed') === 'true',await button.innerText())
    }
    const axes = widget.locator('.axes button')
    check(await axes.count()===3,'controls')
    for (const [i,axis] of ['heads','key','hidden'].entries()) {
      await press(axes.nth(i))
      check((await read()).includes('基线配置'),'initial '+axis)
      for (const [,v,weights,scores,legal] of cases.filter(c=>c[0]===axis)) {
        const option = widget.locator('.choices').getByRole('button',{name:String(v),exact:true})
        await press(option)
        const text = (await read()).replaceAll(',','')
        check([weights,scores,legal].every(x=>text.includes(String(x))),[axis,v,text])
        check(await widget.locator('.track.values i').count()===(i===0?v:8),[axis,v])
        check(await fits(),[width,axis,v])
        data.picks++
        if ((i===1 && v===16) || (i===2 && v===1024)) await screenshot(axis)
      }
      await widget.getByRole('button',{name:'恢复基线'}).click()
      check((await read()).includes('基线配置'),'reset')
    }
    const block = doc.locator('.language-python')
    await block.locator('button.copy').evaluate(el=>el.click())
    check(await page.evaluate(() => window.__paperCopy.at(-1))===snippet,'copy')
    const zip = 'labs/transformer-basics/transformer-basics.zip'
    const link = doc.locator('a[href$="/'+zip+'"]').first()
    const [dl] = await Promise.all([page.waitForEvent('download',{timeout:9000}),link.press('Enter')])
    check(dl.url()===base+zip && dl.suggestedFilename()==='transformer-basics.zip',dl.url())
    await dl.saveAs(work+'/'+kind+'-'+width+'.zip')
    for (const [query,hash] of searches) {
      await page.getByRole('button',{name:'搜索教程',exact:true}).click()
      const panel = page.locator('.VPLocalSearchBox')
      await panel.locator('input[type=search]').fill(query)
      const hit = panel.locator('a.result[href$="/attention-all-you-need#'+hash+'"]').first()
      await hit.waitFor({timeout:9000})
      const urls = await panel.locator('a.result').evaluateAll(links=>links.map(a=>a.href))
      const goal = target+'#'+hash
      const rank = urls.indexOf(goal)+1
      check(rank>0 && rank<=16,[query,urls])
      data.ranks.push(rank)
      await hit.click()
      await page.waitForURL(goal,{timeout:8000})
      await page.waitForFunction(id=>{
        const y=document.getElementById(id)?.getBoundingClientRect().top
        return y>20 && y<innerHeight-20
      },hash,{timeout:8000})
      check(await fits(),hash)
    }
    observations.push(data)
  }
  return {kind,observations,errors}
}
