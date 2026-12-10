async page => {
  const root = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/'
  const course = root + 'course/02-computer-python/'
  const pure = course + 'functions-and-dictionaries#repeat-calculation'
  const log = course + 'exceptions-and-debugging#empty-report-log'
  const errors = [], runs = []
  const check = (condition, message) => { if (!condition) throw new Error(message) }
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', message => {
    if (message.type() === 'error' || /hydration.*mismatch/i.test(message.text())) errors.push(message.text())
  })
  async function search(query, target, anchor) {
    await page.goto(root, {waitUntil: 'networkidle'})
    await page.getByRole('button', {name: '搜索教程'}).click()
    const box = page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(query)
    const result = box.locator('a.result').filter({hasText: query}).first()
    await result.waitFor()
    check(await result.evaluate(a => a.href) === target, 'search ' + query)
    await result.click()
    await page.waitForURL(target)
    await box.waitFor({state:'detached'})
    await page.locator('main #' + anchor).waitFor()
  }
  async function inspect(question, needles, width) {
    const details = page.locator('main details').filter({hasText: question})
    const summary = details.locator('summary')
    await summary.waitFor()
    check(await details.getAttribute('open') === null, 'initial state')
    await summary.focus()
    await summary.press('Enter')
    const answer = await details.innerText()
    check(await details.getAttribute('open') !== null && needles.every(n => answer.includes(n)), question)
    const sizes = []
    for (const size of [16, 19, 22]) {
      const measured = await details.evaluate((el, n) => {
        document.documentElement.style.setProperty('--ev-doc-font-size', n + 'px')
        return {extent:document.documentElement.scrollWidth, font:getComputedStyle(el.querySelector('p')).fontSize}
      }, size)
      check(measured.extent === width && measured.font === size + 'px', JSON.stringify({width, size, measured}))
      sizes.push({size, ...measured})
    }
    await page.evaluate(() => document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await summary.press('Space')
    check(await details.getAttribute('open') === null, 'close answer')
    return sizes
  }
  for (const [width, theme] of [[320,'dark'],[390,'light'],[1280,'light']]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    await search('同一组题数再算一次', pure, 'repeat-calculation')
    const pureHeading = page.locator('main #repeat-calculation')
    const example = await pureHeading.locator('xpath=following::pre[1]').innerText()
    check(example.includes('print(remaining_questions.__doc__)'), 'docstring listing')
    const pureSizes = await inspect('还算纯函数吗', ['正在计算','副作用'], width)
    await search('空报告出在哪一步', log, 'empty-report-log')
    const logHeading = page.locator('main #empty-report-log')
    const logger = await logHeading.locator('xpath=following::pre[1]').innerText()
    check(logger.includes('logger.warning("筛选命中 0 条")') && logger.includes('json.dumps(summarize(selected)'), 'log listing')
    const logSizes = await inspect('只想看值得留意的事件', ['null','0.8','WARNING'], width)
    await page.getByRole('link', {name: '第 204 节的纯函数例子'}).click()
    await page.waitForURL(pure)
    await pureHeading.waitFor()
    await page.goBack()
    await logHeading.waitFor()
    await page.reload({waitUntil:'networkidle'})
    await logHeading.waitFor()
    check(page.url() === log, 'restore log lesson')
    runs.push({width,theme,pureSizes,logSizes,returned:page.url().slice(root.length)})
  }
  check(!errors.length, JSON.stringify(errors))
  return {runs,errors}
}
