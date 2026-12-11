async page => {
  const {base, assets, pages, fixture, saveTo} = __CONFIG__
  const context = page.context()
  const byURL = new Map(assets.map(row => [row.url, row]))
  const requests = []
  const visits = []
  const saved = []
  const errors = []
  const check = (condition, message) => { if (!condition) throw Error(JSON.stringify(message)) }
  page.on('pageerror', error => errors.push(error.message))
  await context.route('https://github.com/**', async route => {
    const request = route.request()
    const item = byURL.get(request.url())
    if (!item || request.method() !== 'GET') {
      errors.push('Unexpected GitHub request '+request.url())
      return route.abort()
    }
    requests.push(item.name)
    await route.fulfill({status:302, headers:{location:fixture+'/'+item.name}})
  })
  for (const [index, entry] of pages.entries()) {
    const width = index % 2 === 0 ? 390 : 1280
    await page.setViewportSize({width, height:900})
    await page.goto(base+entry.directory)
    const main = page.locator('main')
    const link = main.locator('a[href="'+entry.href+'"]').first()
    await link.waitFor({state:'visible'})
    const token = 'reader-'+index
    await page.evaluate(value => window.__releaseReaderVisit=value, token)
    await link.click()
    await page.waitForURL(new URL(entry.href,base).href)
    check(await page.evaluate(() => window.__releaseReaderVisit)===token, {fullReload:entry.href})
    const links = main.locator('a[href*="/releases/download/"]')
    await links.first().waitFor({state:'visible'})
    const actual = await links.evaluateAll(nodes => nodes.map(node => ({
      url:node.href, label:node.textContent.trim(), target:node.target
    })))
    check(JSON.stringify(actual)===JSON.stringify(entry.links), {href:entry.href,actual,wanted:entry.links})
    visits.push({page:entry.path,width,links:actual.length})
    for (const {url} of actual) {
      const item = byURL.get(url)
      if (saved.some(row => row.name===item.name)) continue
      const anchor = main.locator('a[href="'+url+'"]').first()
      const keyboard = saved.length % 2 === 0
      if (keyboard) await anchor.focus()
      const downloadReady = page.waitForEvent('download',{timeout:30000})
      const [download] = await Promise.all([downloadReady,keyboard ? anchor.press('Enter') : anchor.click()])
      check(download.suggestedFilename()===item.name, download.suggestedFilename())
      await download.saveAs(saveTo+'/'+item.name)
      check(await download.failure()===null, item.name)
      await download.delete()
      saved.push({name:item.name,source:entry.path,width,action:keyboard?'Enter':'click'})
    }
  }
  check(errors.length===0, errors)
  check(saved.length===assets.length && requests.length===assets.length && new Set(requests).size===assets.length, requests)
  return {visits,saved,errors}
}
