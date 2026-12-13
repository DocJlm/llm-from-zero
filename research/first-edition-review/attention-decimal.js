async page => {
  const {kind,base,cases} = __CONFIG__
  const errors = [], observations = []
  const check = (ok, message) => { if (!ok) throw Error(JSON.stringify(message)) }
  page.on('pageerror', e => errors.push(e.message.slice(0,200)))
  page.on('console', m => {
    if (m.type()==='error' || /hydration.*mismatch/i.test(m.text())) errors.push(m.text().slice(0,180))
  })
  page.on('response', r => { if (r.status()>=400) errors.push([r.status(),r.url()]) })
  for (const width of [320,1280]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    const r = await page.goto(base+'papers/',{waitUntil:'domcontentloaded'})
    check(r.ok(),'paper list')
    await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
    for (const [query,slug,id] of cases) {
      await page.getByRole('button',{name:'搜索教程',exact:true}).click()
      const panel = page.locator('.VPLocalSearchBox')
      await panel.locator('input[type=search]').fill(query)
      const links = panel.locator('a.result')
      const target = base+slug+'#'+id
      await page.waitForFunction(t=>[...document.querySelectorAll('.VPLocalSearchBox a.result')]
        .some(a=>decodeURIComponent(a.href)===t),target,{timeout:9500})
      const urls = await links.evaluateAll(list=>list.map(a=>decodeURIComponent(a.href)))
      check(urls[0]===target,[query,urls])
      if (id==='which-split') check(!urls.some(url=>url.includes('重算出来为什么差了-0-1-分')),urls)
      await links.first().click()
      await page.waitForURL(url=>decodeURIComponent(url.href)===target,{timeout:8500})
      await page.waitForFunction(name=>{
        const h = document.getElementById(name)
        return h && h.getBoundingClientRect().top>20 && h.getBoundingClientRect().top<innerHeight-20
      },id,{timeout:8500})
      check(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),id)
      observations.push({width,query,first:slug+'#'+id,visibleHits:urls.length})
    }
  }
  return {kind,observations,errors}
}
