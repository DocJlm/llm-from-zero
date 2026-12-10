async page => {
  const root = 'http://127.0.0.1:4267/llm-from-zero/zh-cn'
  const target = root + '/models/kimi-k3#sparse-positions'
  const sourceRoot = 'https://huggingface.co/moonshotai/Kimi-K3.1-Pro/blob/80aff651e9b2d2f5b9f70f92a0a7a77054418e16/'
  const runs = [], errors = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', msg => {
    if (msg.type() === 'error' || /hydration.*mismatch/i.test(msg.text())) errors.push(msg.text())
  })
  const need = (value, label) => { if (!value) throw Error(label) }
  for (const [width, theme] of [[320, 'dark'], [390, 'light'], [1280, 'light']]) {
    await page.emulateMedia({colorScheme: theme, reducedMotion: 'reduce'})
    await page.setViewportSize({width, height: 900})
    await page.goto(root+'/')
    await page.getByRole('button', {name: '搜索教程'}).click()
    const search = page.locator('.VPLocalSearchBox')
    const query = '怎样从长材料里挑位置'
    await search.locator('input[type=search]').fill(query)
    await page.waitForFunction(url => document.querySelector('.VPLocalSearchBox a.result')?.href === url,
      target, {timeout: 45000})
    await search.locator('a.result').first().click()
    await page.waitForURL(target)
    await search.waitFor({state: 'detached'})
    const main = page.locator('main')
    const toggle = main.locator('summary').filter({hasText: '多选一个位置'})
    const answer = main.getByText('把八段的索引分数依次写成', {exact: false})
    need(!await answer.isVisible(), 'initial answer')
    await toggle.focus()
    await toggle.press('Enter')
    await answer.waitFor()
    const text = await answer.innerText()
    need(text.includes('第 7、3 段入选') && text.includes('第 6 段才进入细读范围'), 'selected positions')
    const widths = []
    for (const size of [16, 19, 22]) {
      const measure = await answer.evaluate((el, size) => {
        document.documentElement.style.setProperty('--ev-doc-font-size', size + 'px')
        return [document.documentElement.scrollWidth, getComputedStyle(el).fontSize]
      }, size)
      need(measure[0] === width && measure[1] === size+'px', 'layout ' + JSON.stringify(measure))
      widths.push(measure)
    }
    await page.evaluate(() => document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await toggle.press('Space')
    need(!await answer.isVisible(), 'keyboard close')
    const sources = page.locator('.source-list')
    await sources.locator('summary').click()
    const links = []
    for (const name of ['README.md', 'config.json']) {
      const href = sourceRoot + name
      need(await sources.locator('a[href="'+href+'"]').isVisible(), 'source '+name)
      need(await main.locator('a[href="'+href+'"]').count() > 0, 'article '+name)
      links.push(href)
    }
    await page.reload()
    await main.locator('#sparse-positions').waitFor()
    need(page.url() === target && !await answer.isVisible(), 'anchor after reload')
    runs.push({width, theme, query, target, widths, links})
  }
  need(!errors.length, JSON.stringify(errors))
  return {runs, errors}
}
