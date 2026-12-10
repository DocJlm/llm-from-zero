async page => {
  const root = 'http://127.0.0.1:4267/llm-from-zero/zh-cn'
  const chapter = root+'/models/gemini'
  const errors = [], runs = []
  const need = (test, label) => { if (!test) throw Error(label) }
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', msg => {
    if (msg.type() === 'error' || /hydration.*mismatch/i.test(msg.text())) errors.push(msg.text())
  })
  async function fromSearch(query, id) {
    await page.goto(root+'/')
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box = page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(query)
    const target = chapter+'#'+id
    await page.waitForFunction(href => document.querySelector('.VPLocalSearchBox a.result')?.href === href,
      target, {timeout:45000})
    await box.locator('a.result').first().click()
    await page.waitForURL(target)
    await box.waitFor({state:'detached'})
    await page.locator('main #'+id).waitFor()
  }
  for (const [width,theme] of [[320,'dark'],[390,'light'],[1280,'light']]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    await fromSearch('沿两条引用找全下一层','graphwalks-f1')
    const main = page.locator('main')
    const toggle = main.locator('summary').filter({hasText:'只找到了 D'})
    const answer = main.getByText('如果要求集合完全相等',{exact:false})
    need(!await answer.isVisible(),'initial fold')
    await toggle.focus()
    await toggle.press('Enter')
    await answer.waitFor()
    const body = await answer.innerText()
    need(body.includes('2/3') && body.includes('1/2'),'two partial scores')
    const geometry = []
    for (const size of [16,19,22]) {
      const [extent,font] = await answer.evaluate((el,n) => {
        document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
        return [document.documentElement.scrollWidth,getComputedStyle(el).fontSize]
      },size)
      need(extent === width && font === size+'px','text width')
      geometry.push({size,extent})
    }
    await page.evaluate(() => document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await toggle.press('Space')
    need(!await answer.isVisible(),'fold back')
    await fromSearch('讲义能离线打开','nano-readiness')
    const states = await main.getByText('假设断开来源服务器后',{exact:false}).innerText()
    need(['downloadable','downloading','available','unavailable'].every(s => states.includes(s)),'readiness')
    const sourceList = page.locator('.source-list')
    await sourceList.locator('summary').click()
    const links = await sourceList.locator('a').evaluateAll(items => items.map(a => a.href))
    for (const name of ['gemini_4_carbon_model_evaluation.pdf','gemini_4_neon_model_evaluation.pdf','summarizer-api']) {
      need(links.some(href => href.endsWith(name)),name)
    }
    await page.reload()
    await main.locator('#nano-readiness').waitFor()
    need(page.url() === chapter+'#nano-readiness','reopened link')
    runs.push({width,theme,geometry,links})
  }
  need(errors.length===0,errors.join('\n'))
  return {runs,errors}
}
