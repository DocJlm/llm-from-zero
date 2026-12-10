async page => {
  const root = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/'
  const course = root + 'course/02-computer-python/'
  const results = [], errors = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => { if (m.type() === 'error' || /hydration.*mismatch/i.test(m.text())) errors.push(m.text()) })
  const check = (ok, message) => { if (!ok) throw new Error(message) }
  async function search(query, slug, id) {
    await page.goto(root, {waitUntil:'networkidle'})
    await page.getByRole('button', {name:'搜索教程'}).click()
    const box = page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(query)
    const url = new URL(course + slug + '#' + id).href
    const result = box.locator('a.result').first()
    await result.waitFor()
    check(await result.evaluate(a => a.href) === url, 'result target ' + query)
    await result.click()
    await page.waitForURL(url)
    await box.waitFor({state:'detached'})
    const heading = page.locator('main [id="' + id + '"]')
    await heading.waitFor()
    return heading
  }
  async function measure(element, width) {
    const out = []
    for (const size of [16,19,22]) {
      const data = await element.evaluate((el, n) => {
        document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
        return {extent:document.documentElement.scrollWidth,font:getComputedStyle(el).fontSize}
      },size)
      check(data.extent === width && data.font === size+'px', JSON.stringify({width,size,data}))
      out.push({size,...data})
    }
    await page.evaluate(() => document.documentElement.style.removeProperty('--ev-doc-font-size'))
    return out
  }
  for (const [width,theme] of [[320,'dark'],[390,'light'],[1280,'light']]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    await search('这道题有参考答案吗','text-files-and-json','missing-answer')
    const answer = page.locator('main details').filter({hasText:'多算多少条参考答案'})
    const summary = answer.locator('summary')
    await summary.focus()
    await summary.press('Enter')
    const text = await answer.innerText()
    check(['3,493','1,464','4,957','无法计算'].every(v=>text.includes(v)), 'answer and denominator')
    const jsonSizes = await measure(answer.locator('p').first(),width)
    await summary.press('Space')
    check(await answer.getAttribute('open') === null,'closed')
    await page.reload({waitUntil:'networkidle'})
    await page.locator('main #missing-answer').waitFor()
    const heading = await search('下载本节的 Notebook 实验包','notebooks-and-scripts','打开本书的配套文件')
    const para = heading.locator('xpath=following-sibling::p[1]')
    const labSizes = await measure(para,width)
    const link = para.getByRole('link',{name:'下载本节的 Notebook 实验包'})
    const href = await link.evaluate(a => a.href)
    check(href.endsWith('/labs/notebook-state/notebook-state.zip'),'link')
    const waiting = page.waitForEvent('download')
    await link.focus()
    await link.press('Enter')
    const download = await waiting
    check(await download.failure() === null && download.suggestedFilename() === 'notebook-state.zip','download')
    const stream = await download.createReadStream()
    const bytes = []
    for await (const chunk of stream) bytes.push(...chunk)
    const hash = await page.evaluate(async data => {
      const digest = await crypto.subtle.digest('SHA-256',new Uint8Array(data))
      return Array.from(new Uint8Array(digest),n => n.toString(16).padStart(2,'0')).join('')
    },bytes)
    results.push({width,theme,jsonSizes,labSizes,download:{file:download.suggestedFilename(),bytes:bytes.length,sha256:hash}})
  }
  check(!errors.length,JSON.stringify(errors))
  return {runs:results,errors}
}
