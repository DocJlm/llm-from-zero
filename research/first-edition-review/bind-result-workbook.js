async page => {
  const {root, work, width, theme} = __CONFIG__
  const need = (ok, message) => { if (!ok) throw new Error(message) }
  const hits = [], errors = [], external = []
  const origin = new URL(root).origin
  await page.route('**/*', route => {
    const url = new URL(route.request().url())
    if ((url.protocol === 'https:' || url.protocol === 'http:') && url.origin !== origin) {
      external.push(url.origin)
      return route.abort()
    }
    return route.continue()
  })
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => { if (m.type() === 'error' || /hydration.*mismatch/i.test(m.text())) errors.push(m.text()) })
  await page.setViewportSize({width, height: 900})
  await page.emulateMedia({colorScheme: theme, reducedMotion:'reduce'})
  const slug = '/course/15-applications/agent-control-loop'
  for (const [query,id] of [['查到哪条就读哪条','bind-result'], ['follow_record.py','bind-replay']]) {
    await page.goto(root + '/')
    await page.getByRole('button',{name:'搜索教程'}).click()
    const search = page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill(query)
    const hit = search.locator('a.result').first()
    const href = root + slug + '#' + id
    await page.waitForFunction(href => document.querySelector('.VPLocalSearchBox a.result')?.href === href,href,{timeout:60000})
    await hit.click()
    await page.waitForURL(href)
    await search.waitFor({state:'detached'})
    const heading = page.locator('main #' + id)
    await heading.waitFor()
    hits.push({query,url:page.url(),heading:(await heading.innerText()).trim()})
  }
  const main = page.locator('main')
  const rows = await main.getByRole('table').filter({hasText:'W02 查'}).locator('tbody tr').allTextContents()
  need(rows.length===3 && rows.some(s=>s.includes('W02')&&s.includes('版本')),'case table')
  const link = main.locator('a[href$="/assistant-workbook.zip"]')
  const href = await link.evaluate(a=>a.href)
  need(href === root.replace(/\/zh-cn$/,'') + '/labs/assistant-workbook/assistant-workbook.zip','archive url')
  const [dl] = await Promise.all([page.waitForEvent('download'),link.click()])
  need(dl.suggestedFilename()==='assistant-workbook.zip','filename')
  await dl.saveAs(work + '/assistant-workbook.zip')
  need(!external.length && !errors.length,'unexpected network request or browser error')
  return {width,theme,hits,rows,href,external,errors}
}
