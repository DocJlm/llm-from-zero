async page => {
  const { base, work } = __CONFIG__
  const article = 'models/claude-repairs'
  const paper = 'papers/swe-test-scope'
  const main = page.locator('main .vp-doc')
  const panel = main.getByRole('region', { name: '配对核算 Claude 的公开提交' })
  const pair = panel.getByLabel('甲与乙')
  const scope = panel.getByLabel('题目范围')
  const routes = [
    ['course/14-evaluation-reliability/scoring-text-and-code', '一份真实的求根测试补丁', paper, 'zero'],
    ['course/14-evaluation-reliability/test-contamination', '对 SWE-bench Verified 的复查', paper, 'exposure'],
    ['models/claude-vision', 'Claude 的工具和修复评测', article, 'tools'],
    ['models/devstral', 'Claude 的四份公开提交', article, 'denominator'],
    ['papers/devstral-agents', '两份 Claude 4 提交', article, 'pair'],
    ['course/15-applications/agent-control-loop', 'Claude 的补丁选择实验', article, 'denominator'],
    ['labs/repair-submissions', '配对表', article, 'pair'],
    ['course/14-evaluation-reliability/comparing-uncertain-scores', '两份 Claude 提交的配对表', article, 'pair']
  ]
  const cases = [], layouts = [], errors = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', msg => { if (/hydration.*mismatch/i.test(msg.text())) errors.push(msg.text()) })

  async function visit(path) {
    await page.goto(base + path)
    await page.waitForFunction(() => Boolean(document.querySelector('#app')?.__vue_app__))
  }

  async function readCase() {
    return panel.evaluate(node => {
      const [pair, scope] = [...node.querySelectorAll('select')].map(el => el.value)
      const [both, left_only, right_only, neither] = [...node.querySelectorAll('.legend b')].map(el => Number(el.textContent))
      const [[left, total], [right, other]] = [...node.querySelectorAll('.score span')].map(el => el.textContent.split('/').map(Number))
      const [gap, different] = [...node.querySelectorAll('.compare strong')].map(el => Number(el.textContent.split('=')[1]))
      const [a, b] = [...node.querySelectorAll('.score b')].map(el => el.textContent)
      const bands = [...node.querySelectorAll('.strip span')].map(el => parseFloat(el.style.width))
      if (other !== total || a !== (100*left/total).toFixed(1)+'%' || b !== (100*right/total).toFixed(1)+'%' ||
          [both, left_only, right_only, neither].some((n,i) => Math.abs(100*n/total-bands[i]) > 0.001)) throw Error('score or bar')
      return { pair: Number(pair), scope, both, left_only, right_only, neither, left, right, different, gap, total }
    })
  }

  for (const width of [320, 390, 1280]) {
    await page.setViewportSize({ width, height: 900 })
    await page.emulateMedia({ reducedMotion: 'reduce', colorScheme: width === 320 ? 'dark' : 'light' })
    for (const [from, label, path, target] of routes) {
      await visit(from)
      await main.getByRole('link', { name: label, exact: true }).click()
      await page.waitForURL(base + path + '#' + target)
      await main.locator('#' + target).waitFor()
      if (await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)) throw Error('wide page '+path)
    }
    await panel.waitFor()
    await scope.selectOption('fail')
    const sizes = []
    for (const size of [16, 19, 22]) {
      const actual = await panel.evaluate((node, size) => {
        document.documentElement.style.setProperty('--ev-doc-font-size', size + 'px')
        const overflow = [...node.querySelectorAll('.score,.scores,.compare,.legend,.picker,select')]
          .filter(el => el.scrollWidth > el.clientWidth + 1).map(el => el.className || el.tagName)
        return {
          size: getComputedStyle(document.querySelector('main .vp-doc p')).fontSize,
          control: parseFloat(getComputedStyle(node.querySelector('select')).fontSize),
          width: document.documentElement.scrollWidth,
          overflow
        }
      }, size)
      if (actual.size !== size+'px' || actual.control < size*.91 || actual.control > size+.01 ||
          actual.width !== width || actual.overflow.length) throw Error('layout ' + JSON.stringify(actual))
      sizes.push(actual)
    }
    await page.evaluate(() => document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await scope.selectOption(width === 390 ? 'long' : 'all')
    await panel.screenshot({ path: work + '/pairs-' + width + '.png' })
    if (width === 390) {
      for (let i = 0; i < 6; i++) {
        await pair.selectOption(String(i))
        for (const key of ['all', 'omit', 'fail', 'long']) {
          await scope.selectOption(key)
          cases.push(await readCase())
        }
      }
      const [download] = await Promise.all([
        page.waitForEvent('download'),
        main.getByRole('link', { name: '下载四份提交的复算包', exact: true }).click()
      ])
      if (await download.failure() || download.suggestedFilename() !== 'claude-repairs.zip') throw Error('wrong archive')
      await download.saveAs(work + '/claude-repairs.zip')
    } else {
      await scope.focus()
      await scope.press('ArrowDown')
      if ((await readCase()).total !== 489) throw Error('keyboard subset')
      await scope.press('ArrowDown')
      if ((await readCase()).neither !== 116) throw Error('keyboard failures')
    }
    await main.locator('summary').filter({ hasText: '事后能挑中正确补丁' }).click()
    await main.locator('details[open]').filter({ hasText: '389/500' }).waitFor()
    await main.getByRole('link', { name: 'Lab165 的第二个实验', exact: true }).click()
    await page.waitForURL(base + 'labs/repair-submissions#verified')
    await main.getByRole('link', { name: '两道题的测试清单', exact: true }).click()
    await page.waitForURL(base + paper + '#zero')
    await main.locator('summary').filter({ hasText: '模数换成 100' }).click()
    await main.locator('details[open]').filter({ hasText: '正好有十个解' }).waitFor()
    await visit('')
    await page.getByRole('button', { name: '搜索教程' }).click()
    const search = page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill('测试多考了几件事')
    const hit = search.locator('a.result').filter({ hasText: '测试多考了几件事' }).first()
    await hit.focus()
    await hit.press('Enter')
    await page.waitForURL(base + paper + '#zero')
    const para = main.locator('p').filter({ hasText: '断言就是' }).first()
    await para.waitFor()
    await page.getByRole('button', { name: '收藏本篇', exact: true }).click()
    await para.evaluate(el => {
      const r = el.getBoundingClientRect()
      window.scrollBy({ top: r.top + r.height * .25 - 128, behavior: 'instant' })
    })
    await page.waitForFunction(() => {
      const s = JSON.parse(localStorage.getItem('llm0-reading-bookmark:' + location.pathname) || 'null')
      return s?.position?.heading === 'zero' && s.position.tag === 'P' && Math.abs(s.scrollY - scrollY) < 2
    })
    const before = (await para.boundingBox()).y
    await visit('reading')
    const library = page.locator('.reading-library')
    await library.locator('ol a').filter({ hasText: '修好了为什么还会扣分' }).click()
    await page.waitForFunction(y => {
      const p = [...document.querySelectorAll('main p')].find(el => el.textContent.includes('断言就是'))
      return p && Math.abs(p.getBoundingClientRect().y - y) < 16
    }, before)
    const after = (await para.boundingBox()).y
    await page.getByRole('button', { name: '已收藏', exact: true }).click()
    await page.getByRole('button', { name: '收藏本篇', exact: true }).waitFor()
    layouts.push({ width, sizes, before, after })
  }
  if (errors.length) throw Error(JSON.stringify(errors))
  return { routes, cases, layouts, errors }
}
