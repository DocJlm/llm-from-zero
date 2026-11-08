async page => {
  const base = 'http://127.0.0.1:4264/llm-from-zero/zh-cn/'
  const slugs = ['models/mathstral','papers/numina-aimo','labs/candidate-selection']
  const layouts = [], bookmarks = [], links = [], searches = [], screenshots = [], cases = [], errors = [], warnings = []
  const check = (ok, label) => { if (!ok) throw new Error(label) }
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', msg => {
    if (msg.type() === 'error') errors.push(msg.text())
    if (msg.type() === 'warning') warnings.push(msg.text())
  })
  const ready = async () => {
    await page.locator('.reading-toolbar').waitFor()
    await page.waitForFunction(() => Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  }
  for (const slug of slugs) {
    await page.goto(base + slug)
    await ready()
    await page.getByRole('button',{name:'阅读设置',exact:true}).click()
    await page.locator('#reading-preferences input[min="16"]').press('End')
    await page.keyboard.press('Escape')
    const fav = page.getByRole('button',{name:'收藏本篇',exact:true})
    if (await fav.count()) await fav.click()
    const exercises = page.locator('.vp-doc details.check-question')
    check(await exercises.count() === 3,'exercise count')
    for (const exercise of await exercises.all()) {
      await exercise.locator('summary').click()
      check(await exercise.getAttribute('open') !== null,'expand exercise')
      await exercise.locator('summary').click()
    }
    for (const width of [320,390,768,1365]) {
      await page.setViewportSize({width,height:900})
      for (const dark of [false,true]) {
        await page.evaluate(dark => document.documentElement.classList.toggle('dark',dark),dark)
        await page.waitForTimeout(120)
        const result = await page.evaluate(() => ({
          viewport:innerWidth,pageWidth:document.documentElement.scrollWidth,
          font:getComputedStyle(document.documentElement).getPropertyValue('--ev-doc-font-size').trim(),
          badFormula:document.querySelectorAll('.katex-error').length,
          widgetOverflow:[...document.querySelectorAll('.lab64,.lab64-controls')].some(n=>n.scrollWidth>n.clientWidth+1)
        }))
        check(result.font==='22px' && result.pageWidth===width && !result.badFormula && !result.widgetOverflow,JSON.stringify({slug,width,dark,result}))
        layouts.push({slug,width,dark,...result})
        if ((width===390 && dark) || (width===1365 && !dark)) {
          const target=page.locator(slug.startsWith('labs')?'.lab64':'.vp-doc h2').first()
          await target.evaluate(n=>scrollTo({top:n.getBoundingClientRect().top+scrollY-95,behavior:'instant'}))
          await page.waitForTimeout(550)
          const path='.references/math-selection-pages-v1/'+slug.replace('/','-')+'-'+width+'.png'
          await page.screenshot({path,animations:'disabled'})
          screenshots.push(path)
        }
      }
    }
    await page.locator('.vp-doc h2').last().evaluate(n=>scrollTo({top:n.getBoundingClientRect().top+scrollY,behavior:'instant'}))
    await page.waitForTimeout(850)
    const y=await page.evaluate(()=>JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))?.scrollY)
    check(y>0,'saved scroll')
    await page.reload()
    await ready()
    await page.getByRole('button',{name:'已收藏',exact:true}).waitFor()
    await page.waitForFunction(y=>Math.abs(scrollY-y)<6,y,{timeout:8000})
    bookmarks.push({slug,y})
  }

  const lab=page.getByRole('region',{name:'候选答案选择实验'})
  const field = example => lab.locator('select').filter({has:page.locator('option[value="'+example+'"]')})
  async function answer(text) {
    await lab.locator('output').getByText(text,{exact:false}).first().waitFor()
    cases.push(text)
  }
  await answer('交付 3 张桌子（h1）')
  await lab.locator('summary').filter({hasText:'h3'}).click()
  check(await lab.getByText(/剩下的两本不计/).isVisible(),'full candidate text')
  await field('plurality').selectOption('max_outcome')
  await answer('交付 4 张桌子（h4）')
  await field('study-time').selectOption('study-time')
  await answer('交付 36 分钟（a4）')
  await field('plurality').selectOption('step_product')
  await answer('交付 36 分钟（a4）')
  await field('plurality').selectOption('weighted_outcome_sum')
  await answer('交付 36 分钟（a4）')
  await field('1').first().selectOption('1')
  await lab.locator('select').filter({has:page.getByRole('option',{name:'a6',exact:true})}).selectOption({label:'a6'})
  await answer('没有可交付的答案')
  await field('study-time').selectOption('practice-cards')
  await answer('交付 32 张卡片（e1）')
  const downloadPromise=page.waitForEvent('download')
  await page.getByRole('link',{name:'下载 Lab64 候选选择实验包'}).click()
  const download=await downloadPromise
  await download.saveAs('.references/math-selection-pages-v1/browser.zip')
  check(await download.failure()===null,'download failed')
  for (const [from,to] of [
    ['course/11-reinforcement/test-time-compute','models/mathstral'],
    ['course/11-reinforcement/test-time-compute','papers/numina-aimo'],
    ['course/11-reinforcement/test-time-compute','labs/candidate-selection'],
    ['models/mistral-early','models/mathstral'],['models/mathstral','papers/numina-aimo'],
    ['papers/numina-aimo','labs/candidate-selection'],['labs/candidate-selection','models/mathstral']
  ]) {
    await page.goto(base+from)
    await ready()
    await page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+to+'"]').first().click()
    await page.waitForURL(base+to)
    links.push({from,to})
  }
  await page.getByRole('button',{name:'搜索教程',exact:true}).click()
  for(const [q,slug] of [['Mathstral','models/mathstral'],['NuminaMath','papers/numina-aimo'],['候选里有正确答案','labs/candidate-selection']]){
    await page.getByRole('searchbox').fill(q)
    await page.waitForFunction(s=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes('/'+s)),slug)
    searches.push(q)
  }
  await page.keyboard.press('Escape')
  check(!errors.length,'browser errors '+JSON.stringify(errors))
  return {layouts,bookmarks,links,searches,cases,screenshots,errors,warnings,download:download.suggestedFilename()}
}
