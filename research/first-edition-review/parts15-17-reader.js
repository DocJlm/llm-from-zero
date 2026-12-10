async page => {
const {routes, guides, downloads, width, search, directory, anchors} = __CONFIG__
  const origin = 'http://127.0.0.1:4270'
  const base = '/llm-from-zero'
  const errors = [], visits = [], files = []
  const requireValue = (ok, message) => { if (!ok) throw Error(message) }
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => { if (/hydration.*mismatch/i.test(m.text())) errors.push(m.text()) })
  await page.setViewportSize({width, height: 900})
  await page.emulateMedia({colorScheme: width === 390 ? 'dark' : 'light', reducedMotion: 'reduce'})

  async function ready(link) {
    await page.waitForURL(url => url.pathname === base + link)
    await page.waitForFunction(expected => document.querySelector('main .vp-doc h1')?.id === expected, anchors[link])
  }
  async function article() {
    return page.locator('main .vp-doc').first().evaluate(el => ({
      title: el.querySelector('h1').textContent.replace(/#/g, '').trim(),
      pageWidth: document.documentElement.scrollWidth,
      archives: [...new Set([...el.querySelectorAll('a[href*=".zip"]')].map(a => new URL(a.href).pathname)
        .filter(p => p.startsWith('/llm-from-zero/labs/') && p.endsWith('.zip')))].sort()
    }))
  }
  async function download(address) {
    const link = page.locator('main .vp-doc a[href="' + base + '/labs/' + address + '"]').first()
    const [file] = await Promise.all([page.waitForEvent('download'), link.click()])
    const name = address.split('/').pop()
    requireValue(file.suggestedFilename() === name, 'archive name ' + address)
    await file.saveAs(directory + '/' + name)
    requireValue((await file.failure()) === null, 'download ' + name)
    files.push(name)
  }

  if (search) {
    await page.goto(origin + base + '/zh-cn/')
    await page.getByRole('button', {name: '搜索教程'}).click()
    const box = page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill('哪些题的结果变了')
    await box.locator('a.result').filter({hasText: '多对四题'}).first().click()
    await page.waitForURL(url => url.hash === '#paired-margins')
    const heading = page.locator('#paired-margins')
    await heading.waitFor()
    const table = heading.locator('xpath=following::table[1]')
    const values = await table.locator('tbody tr').allTextContents()
    requireValue(values.length === 5 && values[4].includes('170'), 'paired table')
    requireValue(await table.evaluate(t => t.scrollWidth <= t.clientWidth + 1), 'paired table needs horizontal scrolling')
    const listing = heading.locator('xpath=following::pre[1]')
    requireValue((await listing.innerText()).includes('disagreements.append'), 'Python listing')
    await heading.scrollIntoViewIfNeeded()
    await page.screenshot({path: directory + '/margins-' + width + '.png'})
  }
  await page.goto(origin + base + routes[0].link)
  for (const route of routes) {
    await ready(route.link)
    const view = await article()
    requireValue(view.pageWidth === width, route.link + ' width ' + view.pageWidth)
    const widget = {1605: '.budget-observations', 1608: '.audio-pair', 1610: '.kokoro-playback'}[route.order]
    if (widget) {
      const select = page.locator(widget + ' select').first()
      await select.waitFor()
      const choices = await select.locator('option').evaluateAll(nodes => nodes.map(o => o.value))
      const initial = await select.inputValue()
      for (const value of choices) {
        await select.selectOption(value)
        const bounds = await select.boundingBox()
        requireValue(bounds && bounds.x >= 0 && bounds.x + bounds.width <= width + 1, 'selector bounds ' + route.order)
        requireValue(await select.inputValue() === value, 'request selection')
        requireValue(await page.evaluate(() => document.documentElement.scrollWidth) === width, 'overflow after choosing ' + value)
      }
      await select.selectOption(initial)
      view.selectorChoices = choices.length
    }
    if (downloads[route.order]?.course) await download(downloads[route.order].course)
    if (guides[route.order]) {
      const guide = '/zh-cn/labs/' + guides[route.order]
      const selector = 'a[href="' + base + guide + '"], a[href^="' + base + guide + '#"]'
      const link = page.locator('main .vp-doc').locator(selector).first()
      await link.click()
      await ready(guide)
      view.guide = {link: guide, ...await article()}
      requireValue(view.guide.archives.length > 0, 'no download on ' + guide)
      if (downloads[route.order]?.guide) await download(downloads[route.order].guide)
      await page.goBack()
      await ready(route.link)
    }
    requireValue(view.archives.length || view.guide?.archives.length, 'no experiment from ' + route.link)
    const next = page.locator('.pager-link.next')
    if (route.next) {
      const href = await next.getAttribute('href')
      requireValue(href === base + route.next, 'next ' + route.order + ': ' + href)
      if (route.order !== routes[routes.length-1].order) await next.click()
    }
    visits.push({order: route.order, link: route.link, ...view})
  }
  requireValue(!errors.length, JSON.stringify(errors))
  return {width, visits, files, errors}
}
