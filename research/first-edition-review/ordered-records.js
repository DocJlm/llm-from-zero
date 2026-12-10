async page => {
  const root = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/'
  const base = root + 'course/02-computer-python/'
  const target = base + 'functions-and-dictionaries#ordered-record-ids'
  const errors = [], runs = []
  const check = (ok, message) => { if (!ok) throw new Error(message) }
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', message => {
    if (message.type() === 'error' || /hydration.*mismatch/i.test(message.text())) errors.push(message.text())
  })
  for (const [width, theme] of [[320, 'dark'], [390, 'light'], [1280, 'light']]) {
    await page.setViewportSize({width, height: 900})
    await page.emulateMedia({colorScheme: theme, reducedMotion: 'reduce'})
    await page.goto(root, {waitUntil: 'networkidle'})
    await page.getByRole('button', {name: '搜索教程'}).click()
    const box = page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill('保留第一次出现的位置')
    const result = box.locator('a.result').filter({hasText: '保留第一次出现的位置'}).first()
    await result.waitFor()
    check(await result.evaluate(a => a.href) === target, 'search destination')
    await result.click()
    await page.waitForURL(target)
    await box.waitFor({state: 'detached'})
    const heading = page.locator('main #ordered-record-ids')
    await heading.waitFor()
    const example = heading.locator('xpath=following::pre[1]')
    check((await example.innerText()).includes('ordered.append(record_id)'), 'ordered example')
    const answer = page.locator('main details').filter({hasText: '为什么周二也多了一道'})
    const summary = answer.locator('summary')
    await summary.waitFor()
    check(await answer.getAttribute('open') === null, 'initial state')
    await summary.focus()
    await summary.press('Enter')
    check(await answer.getAttribute('open') !== null, 'keyboard expand')
    const outputs = ["[['r003'], ['r003']]", "[['r003'], []]"]
    const content = await answer.innerText()
    check(content.includes('two_days = [[]] * 2') && outputs.every(v => content.includes(v)), 'nested example')
    const sizes = []
    for (const size of [16, 19, 22]) {
      const measured = await answer.evaluate((el, size) => {
        document.documentElement.style.setProperty('--ev-doc-font-size', size + 'px')
        return {extent: document.documentElement.scrollWidth, font: getComputedStyle(el.querySelector('p')).fontSize}
      }, size)
      check(measured.extent === width && measured.font === size + 'px', JSON.stringify({width, size, measured}))
      sizes.push({size, ...measured})
    }
    await page.evaluate(() => document.documentElement.style.removeProperty('--ev-doc-font-size'))
    const link = answer.getByRole('link', {name: '对象与副本'})
    const next = await link.evaluate(a => a.href)
    check(next.split('#')[0] === base + 'classes-and-objects', 'related lesson')
    await summary.press('Space')
    check(await answer.getAttribute('open') === null, 'keyboard collapse')
    await page.reload({waitUntil: 'networkidle'})
    await heading.waitFor()
    check(page.url() === target, 'restore anchor')
    await summary.focus()
    await summary.press('Enter')
    await link.click()
    await page.waitForURL(next)
    await page.locator('main h1').filter({hasText: '类与对象'}).waitFor()
    await page.goBack()
    await heading.waitFor()
    check(page.url() === target, 'return from related chapter')
    runs.push({width, theme, sizes, outputs, next, returned: page.url()})
  }
  check(!errors.length, JSON.stringify(errors))
  return {runs, errors}
}
