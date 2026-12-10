async page => {
  const root = 'http://127.0.0.1:4270/llm-from-zero/zh-cn/'
  const course = root + 'course/07-first-training/'
  const section = '只换掉测试文本，哪一步会最先出现差异'
  const paths = ['from-documents-to-training', 'reading-training-results', 'designing-controlled-experiments', 'moving-training-to-gpu']
  const errors = [], visits = []
  page.on('pageerror', error => errors.push(error.message))
  for (const width of [390, 1280]) {
    await page.setViewportSize({width, height: 900})
    await page.emulateMedia({colorScheme: width === 390 ? 'dark' : 'light', reducedMotion: 'reduce'})
    await page.goto(root)
    await page.getByRole('button', {name: '搜索教程'}).click()
    const search = page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill(section)
    await search.locator('a.result').filter({hasText: section}).first().click()
    await page.waitForURL(course + paths[1] + '#changed-test-text')
    const sectionLink = page.locator('main #changed-test-text')
    if (!(await sectionLink.innerText()).includes(section)) throw Error('missing held-out exercise')
    for (const [i, path] of paths.entries()) {
      await page.goto(course + path)
      const link = page.locator('main').getByRole('link', {name: '第七编实验包', exact: true})
      const href = await link.getAttribute('href')
      if (href !== '/llm-from-zero/labs/first-training/first-training.zip') throw Error(href)
      await link.scrollIntoViewIfNeeded()
      const [download] = await Promise.all([page.waitForEvent('download'), link.click()])
      const filename = 'tmp/part07-reader-' + width + '-' + (701 + i) + '.zip'
      await download.saveAs(filename)
      if (await download.failure()) throw Error('download failed')
      const layout = await page.evaluate(() => [innerWidth, document.documentElement.scrollWidth])
      if (layout[0] !== width || layout[1] !== width) throw Error('page overflow ' + path)
      visits.push({width, page: path, href, filename, suggested: download.suggestedFilename()})
    }
  }
  if (errors.length) throw Error(errors.join('\n'))
  return {visits, errors}
}
