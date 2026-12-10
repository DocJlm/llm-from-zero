async page => {
  const {base, records} = __CONFIG__
  const widths = []
  for (const width of [320,1280]) {
    await page.setViewportSize({width, height:900})
    await page.goto(base+'papers/')
    const directory = page.locator('main .content-directory')
    const field = directory.getByLabel('筛选本目录')
    const cards = directory.locator('a.directory-chapter')
    const status = directory.getByRole('status')
    const results = async () => (await cards.evaluateAll(links=>links.map(a=>new URL(a.href).pathname.split('/zh-cn/')[1]))).sort()
    for (const record of records) {
      await field.fill(record.url)
      const expected = record.papers.map(p=>p.slug).sort()
      await page.waitForFunction(n=>document.querySelector('main .directory-filter [role=status]')?.textContent.trim()===n+' 篇',expected.length)
      if (JSON.stringify(await results())!==JSON.stringify(expected)) throw Error(record.url)
      const originals = await directory.locator('small a').evaluateAll(links=>links.map(a=>[a.href,a.textContent.trim()]))
      const wanted = record.papers.map(p=>[p.link,p.title])
      if (JSON.stringify(originals.sort())!==JSON.stringify(wanted.sort())) throw Error('external links '+record.url)
    }
    await field.fill('arXiv: 2604.14148v1')
    const three = await results()
    if (three.join()!=='papers/seedance,papers/seedance-audio-video,papers/seedance-evaluation') throw Error('arXiv selector '+three)
    await field.fill('MFlashKV')
    const row = directory.locator('li').filter({has:page.locator('a.directory-chapter[href$="/papers/mflashkv"]')})
    await row.locator('a.directory-chapter').focus()
    await page.keyboard.press('Enter')
    await page.waitForURL(base+'papers/mflashkv')
    await page.locator('main #latency-gate').waitFor()
    if (await page.evaluate(()=>document.documentElement.scrollWidth!==innerWidth)) throw Error('article overflow')
    widths.push({width, url_filters:records.length, shared_paper:three})
  }
  return {widths}
}
