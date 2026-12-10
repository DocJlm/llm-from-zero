async page => {
  const start = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/'
  const id = 'count-distinct-words'
  const target = start + 'course/05-text-language/sampling#' + id
  const runs = [], errors = []
  const need = (value, name) => { if (!value) throw new Error(name) }
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', msg => {
    if (msg.type() === 'error' || /hydration.*mismatch/i.test(msg.text())) errors.push(msg.text())
  })
  for (const [width,theme] of [[320,'dark'],[390,'light'],[1280,'light']]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    await page.goto(start,{waitUntil:'networkidle'})
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box = page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill('用词有多少变化')
    const result = box.locator('a.result').filter({hasText:'用词有多少变化'}).first()
    await result.waitFor()
    need(await result.evaluate(el => el.href)===target,'search target')
    await result.click()
    await page.waitForURL(target)
    await box.waitFor({state:'detached'})
    const main = page.locator('main')
    const section = main.locator('#'+id)
    const table = section.locator('xpath=following::table[1]')
    await table.locator('tbody tr').nth(2).waitFor()
    const entries = await table.locator('tbody tr').allTextContents()
    need(entries.length === 3 && entries[1].includes('地图→找'),'adjacent pairs')
    const toggle = main.getByText('把第三条再收录一次，哪两个分数会变？',{exact:true})
    const answer = main.getByText('多出来的一条“找 出口”',{exact:false})
    need(!await answer.isVisible(),'initial exercise')
    await toggle.focus()
    await toggle.press('Enter')
    await answer.waitFor()
    const text = await answer.innerText()
    need(['4/8','4/10','3/8','3/10','3/5','3/6'].every(s=>text.includes(s)),'exercise results')
    const geometry=[]
    for (const size of [16,19,22]) {
      const measurements = await answer.evaluate((el,size)=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        return {pageWidth:document.documentElement.scrollWidth, font:getComputedStyle(el).fontSize}
      },size)
      need(measurements.pageWidth===width && measurements.font===size+'px',JSON.stringify({width,size,...measurements}))
      geometry.push({size,...measurements})
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await toggle.press('Space')
    need(!await answer.isVisible(),'closed exercise')
    const source = page.locator('.source-list')
    await source.locator('summary').click()
    const links = await source.locator('a').evaluateAll(items=>items.map(a=>a.href))
    need(['https://aclanthology.org/N16-1014/','https://aclanthology.org/2022.acl-short.86/'].every(x=>links.includes(x)),'source links')
    await page.reload({waitUntil:'networkidle'})
    await section.waitFor()
    need(page.url()===target,'anchor after reload')
    runs.push({width,theme,geometry,entries,sources:links})
  }
  need(errors.length===0,JSON.stringify(errors))
  return {runs,errors}
}
