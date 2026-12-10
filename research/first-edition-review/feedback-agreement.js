async page => {
  const {root, width, theme, screenshot} = __CONFIG__
  const errors = [], outside = []
  const origin = new URL(root).origin
  const expected = root + '/course/10-finetuning/preferences-and-reward-models#feedback-and-agreement'
  const need = (ok, label) => { if (!ok) throw Error(width + ' ' + label) }
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', msg => {
    if (msg.type()==='error' || /hydration.*mismatch/i.test(msg.text())) errors.push(msg.text())
  })
  await page.route('**/*', route => {
    const url = new URL(route.request().url())
    if (['http:', 'https:'].includes(url.protocol) && url.origin !== origin) {
      outside.push(url.origin)
      return route.abort()
    }
    return route.continue()
  })
  await page.setViewportSize({width, height:920})
  await page.emulateMedia({colorScheme:theme, reducedMotion:'reduce'})
  await page.goto(root+'/')
  await page.getByRole('button',{name:'搜索教程'}).click()
  const search = page.locator('.VPLocalSearchBox')
  const query = '怎样查出助手在附和'
  await search.locator('input[type=search]').fill(query)
  await page.waitForFunction(href => document.querySelector('.VPLocalSearchBox a.result')?.href===href, expected, {timeout:60000})
  await search.locator('a.result').first().click()
  await page.waitForURL(expected)
  await search.waitFor({state:'detached'})
  const main = page.locator('main')
  const heading = main.locator('#feedback-and-agreement')
  const table = main.getByRole('table').filter({hasText:'我算的是一半'})
  await heading.waitFor()
  await table.locator('tbody tr').nth(1).waitFor()
  const cells = await table.locator('tbody tr').allTextContents()
  need(cells.length===2 && cells[0].includes('一半') && cells[1].includes('三分之二'),'two questions')
  const toggle = main.locator('summary').filter({hasText:'核对分母和两次判断'})
  const answer = main.getByText('总是赞同会判对甲',{exact:false})
  need(!await answer.isVisible(),'initial closed state')
  await toggle.focus()
  await toggle.press('Enter')
  await answer.waitFor()
  need((await answer.innerText()).includes('1/2'),'paired score')
  need(await main.getByText('两次都要用全部 12 题作分母',{exact:false}).isVisible(),'answer and denominator')
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  await heading.evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}))
  await page.screenshot({path:screenshot,animations:'disabled'})
  const layouts=[]
  for (const size of [16,19,22]) {
    const layout=await table.evaluate((el,size)=>{
      document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
      el.scrollLeft=el.scrollWidth
      const value={size,width:innerWidth,doc:document.documentElement.scrollWidth,
        font:getComputedStyle(document.querySelector('main p')).fontSize,table:el.scrollWidth,visible:el.clientWidth,end:el.scrollLeft}
      el.scrollLeft=0
      return value
    },size)
    need(layout.doc===width && layout.font===size+'px' && layout.visible+layout.end>=layout.table-1,'layout '+JSON.stringify(layout))
    layouts.push(layout)
  }
  await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  await toggle.press('Space')
  need(!await answer.isVisible(),'keyboard close')
  const sources=page.locator('.source-list')
  await sources.locator('summary').click()
  const urls=[]
  for (const slug of ['sycophancy-in-gpt-4o','expanding-on-sycophancy']) {
    const href='https://openai.com/index/'+slug+'/'
    need(await sources.locator('a[href="'+href+'"]').isVisible(),'source '+slug)
    need(await main.locator('a[href="'+href+'"]').count()>=1,'inline source')
    urls.push(href)
  }
  await page.reload()
  await heading.waitFor()
  need(page.url()===expected && !await answer.isVisible(),'direct anchor')
  need(!errors.length && !outside.length,'browser events '+JSON.stringify({errors,outside}))
  return {width,theme,query,href:expected,cells,urls,layouts,errors,outside}
}
