async page => {
  const origin = 'http://127.0.0.1:4263'
  const base = origin + '/llm-from-zero/zh-cn/'
  const slugs = ['models/magistral', 'papers/magistral', 'labs/operation-order']
  const layouts = [], bookmarks = [], searches = [], links = [], screenshots = [], warnings = [], errors = []
  const check = (condition, message) => { if (!condition) throw new Error(message) }
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', msg => {
    if (msg.type() === 'warning') warnings.push(msg.text())
    if (msg.type() === 'error') errors.push(msg.text())
  })
  const ready = async () => {
    await page.locator('.vp-doc h1').waitFor()
    await page.waitForFunction(() => Boolean(document.querySelector('#app')?.__vue_app__))
    await page.locator('.reading-toolbar').waitFor()
  }
  const capture = async name => {
    const path = '.references/magistral-pages-v1/' + name + '.png'
    await page.screenshot({ path, animations: 'disabled' })
    screenshots.push(path)
  }
  await page.context().grantPermissions(['clipboard-read', 'clipboard-write'], { origin })
  for (const slug of slugs) {
    await page.goto(base + slug)
    await ready()
    await page.getByRole('button', { name: '阅读设置', exact: true }).click()
    await page.locator('#reading-preferences input[min="16"]').press('End')
    await page.keyboard.press('Escape')
    const favorite = page.getByRole('button', { name: '收藏本篇', exact: true })
    if (await favorite.count()) await favorite.click()
    const answers = page.locator('details.check-question')
    check(await answers.count() === 3, 'exercise count ' + slug)
    for (const answer of await answers.all()) {
      await answer.locator('summary').click()
      check(await answer.getAttribute('open') !== null, 'exercise open')
      await answer.locator('summary').click()
    }
    for (const width of [320, 390, 768, 1365]) {
      await page.setViewportSize({ width, height: 900 })
      for (const dark of [false, true]) {
        await page.evaluate(dark => document.documentElement.classList.toggle('dark', dark), dark)
        await page.waitForTimeout(100)
        const measurement = await page.evaluate(() => ({
          viewport: innerWidth,
          pageWidth: document.documentElement.scrollWidth,
          font: getComputedStyle(document.documentElement).getPropertyValue('--ev-doc-font-size').trim(),
          formulaErrors: document.querySelectorAll('.katex-error').length,
          widgetOverflow: [...document.querySelectorAll('.magistral-lab')].some(el => el.scrollWidth > el.clientWidth + 1)
        }))
        check(measurement.pageWidth <= width + 1 && !measurement.widgetOverflow && !measurement.formulaErrors, JSON.stringify({slug,width,dark,measurement}))
        layouts.push({ slug, width, dark, ...measurement })
        if ((width === 390 && dark) || (width === 1365 && !dark)) {
          const subject = page.locator(slug.startsWith('models') ? '[data-numeric-scroll]' : '.magistral-lab').first()
          await subject.evaluate(el => window.scrollTo({top: el.getBoundingClientRect().top + scrollY - 95, behavior:'instant'}))
          await page.waitForTimeout(600)
          await capture(slug.replace('/', '-') + '-' + width)
        }
      }
    }
    await page.evaluate(() => {
      const last = [...document.querySelectorAll('.vp-doc h2')].at(-1)
      window.scrollTo({top:last.getBoundingClientRect().top + scrollY, behavior:'instant'})
    })
    await page.waitForTimeout(850)
    const y = await page.evaluate(() => JSON.parse(localStorage.getItem('llm0-reading-bookmark:' + location.pathname))?.scrollY)
    check(y > 0, 'stored progress ' + slug)
    await page.reload()
    await ready()
    await page.getByRole('button', {name:'已收藏',exact:true}).waitFor()
    await page.waitForFunction(y => Math.abs(scrollY-y) < 6, y, {timeout:8000})
    bookmarks.push({slug, savedScroll:y})
  }
  const reward = page.getByRole('region',{name:'工序卡奖励计算器'})
  const preset = reward.getByRole('combobox').nth(0)
  await preset.selectOption('equal_reward')
  check((await reward.locator('output').innerText()).includes('过滤这组'), 'equal group filter')
  const notes = reward.getByRole('slider')
  await notes.press('ArrowRight')
  check((await reward.locator('output').innerText()).includes('保留这组'), 'length changes group')
  check((await reward.locator('tbody tr').last().innerText()).includes('1.075'), 'length penalty')
  await reward.getByRole('combobox').nth(1).selectOption('missing_eos')
  check((await reward.locator('tbody tr').last().locator('td').nth(1).innerText()) === '0', 'format gate')
  await preset.selectOption('all_wrong')
  check((await reward.locator('output').innerText()).includes('保留这组'), 'all wrong unequal rewards')
  const code = page.locator('.vp-doc div[class*="language-"]').first()
  const commands = await code.locator('pre code').innerText()
  await code.hover()
  await code.getByTitle('复制代码',{exact:true}).click()
  await page.waitForFunction(expected => navigator.clipboard.readText().then(t => t.replace(/\r\n/g,'\n').trimEnd() === expected.trimEnd()), commands)
  const waitDownload = page.waitForEvent('download')
  await page.getByRole('link',{name:/下载工序卡 CPU 包/}).click()
  const download = await waitDownload
  await download.saveAs('.references/magistral-pages-v1/browser-download.zip')
  check(await download.failure() === null, 'download failed')
  await page.locator('.vp-doc a[href$="#magistral-clip"]').click()
  await page.waitForURL(/papers\/magistral#magistral-clip$/)
  const clip = page.getByRole('region',{name:'概率比值裁剪实验'})
  check((await clip.locator('output').innerText()).includes('1.28'), 'initial positive clip')
  await clip.getByRole('combobox').nth(0).selectOption('-1')
  check((await clip.locator('output').innerText()).includes('-1.30'), 'negative advantage upper bound')
  await clip.getByRole('slider').press('Home')
  check((await clip.locator('output').innerText()).includes('-0.80'), 'negative advantage lower bound')
  for (const [from, target] of [
    ['course/11-reinforcement/reasoning-model-pipeline','models/magistral'],
    ['course/11-reinforcement/group-relative-objectives','papers/magistral'],
    ['course/11-reinforcement/answer-verifiers','labs/operation-order'],
    ['models/magistral','papers/magistral'], ['papers/magistral','labs/operation-order']]) {
    await page.goto(base + from)
    await ready()
    await page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+target+'"]').first().click()
    await page.waitForURL(base + target)
    links.push({from,target})
  }
  await page.getByRole('button',{name:'搜索教程',exact:true}).click()
  for (const [query,target] of [['四张工序卡','labs/operation-order'],['带读 Magistral','papers/magistral'],['Magistral','models/magistral']]) {
    await page.getByRole('searchbox').fill(query)
    await page.waitForFunction(target => [...document.querySelectorAll('[role="option"] a')].some(a => a.getAttribute('href')?.includes('/'+target)),target)
    searches.push({query,target})
  }
  await page.keyboard.press('Escape')
  await page.setViewportSize({width:390,height:844})
  await page.getByRole('button',{name:'目录',exact:true}).click()
  check((await page.locator('#VPSidebarNav').innerText()).includes('四张工序卡'),'sidebar missing lab')
  await page.keyboard.press('Escape')
  return {layouts,bookmarks,searches,links,screenshots,warnings,errors,download:download.suggestedFilename(),clipCases:3,rewardCases:4,copy:true}
}
