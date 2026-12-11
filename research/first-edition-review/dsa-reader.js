async page => {
  const { base, work } = __CONFIG__
  const article = 'papers/deepseek-v32'
  const main = page.locator('main .vp-doc')
  const panel = main.getByRole('region', { name: '四个位置的候选与权重' })
  const position = panel.getByLabel('查询位置')
  const budget = panel.getByLabel('名额')
  const decode = panel.getByLabel('逐词解码')
  const routes = [
    ['models/deepseek-v3', 'V3.2 的索引器怎样挑位置', 'two-scores'],
    ['models/deepseek-shared-history', 'V3.2 的四字实验', 'first-slot'],
    ['labs/deepseek-mechanisms', 'V3.2 的预填和解码对照', 'reader-run'],
    ['course/09-modern-architectures/latent-attention', 'V3.2 第一行的两个候选槽', 'first-slot'],
    ['course/11-reinforcement/group-relative-objectives', '旧策略采样的梯度复算', 'ratio-gradient'],
    ['course/15-applications/task-state-and-memory', '两次库存查询的消息对照', 'tool-turn']
  ]
  const cases = [], layouts = [], errors = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', msg => { if (/hydration.*mismatch/i.test(msg.text())) errors.push(msg.text()) })

  async function visit(path) {
    await page.goto(base + path)
    await page.waitForFunction(() => Boolean(document.querySelector('#app')?.__vue_app__))
  }

  async function readCase() {
    return panel.evaluate(node => ({
      slots: Array.from(node.querySelectorAll('[data-slot]'), span =>
        span.textContent.trim() === '空位' ? null : Number(span.textContent)),
      weights: Array.from(node.querySelectorAll('[data-position]'), row =>
        Array.from(row.querySelectorAll('[data-weight]'), val => [Number(val.dataset.weight), val.textContent]))
    }))
  }

  for (const width of [320, 390, 1280]) {
    await page.setViewportSize({ width, height: 900 })
    await page.emulateMedia({ reducedMotion: 'reduce', colorScheme: width === 320 ? 'dark' : 'light' })
    for (const [from, label, target] of routes) {
      await visit(from)
      await main.getByRole('link', { name: label, exact: true }).click()
      await page.waitForURL(base + article + '#' + target)
      await main.locator('#' + target).waitFor()
    }
    await panel.waitFor()
    await budget.selectOption('4')
    const sizes = []
    for (const size of [16, 19, 22]) {
      const actual = await panel.evaluate((node, size) => {
        document.documentElement.style.setProperty('--ev-doc-font-size', size + 'px')
        const overflow = [...node.querySelectorAll('.head,.slots,.entry,.controls')]
          .filter(el => el.scrollWidth > el.clientWidth + 1).map(el => el.className)
        return {
          size: getComputedStyle(document.querySelector('main .vp-doc p')).fontSize,
          control: getComputedStyle(node.querySelector('select')).fontSize,
          width: document.documentElement.scrollWidth,
          overflow
        }
      }, size)
      if (actual.size !== size+'px' || actual.control !== size+'px' ||
          actual.width !== width || actual.overflow.length) throw Error('layout ' + JSON.stringify(actual))
      sizes.push(size)
    }
    await page.evaluate(() => document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await budget.selectOption('2')
    await position.selectOption(width === 320 ? '0' : '3')
    await panel.screenshot({ path: work + '/slots-' + width + '.png' })
    if (width === 390) {
      for (let p = 0; p < 4; p++) {
        await position.selectOption(String(p))
        for (let k = 1; k <= 4; k++) {
          await budget.selectOption(String(k))
          for (const step of [false, true]) {
            await decode.setChecked(step)
            cases.push({ position: p, budget: k, decode: step, ...await readCase() })
          }
        }
      }
      const [download] = await Promise.all([
        page.waitForEvent('download'),
        main.getByRole('link', { name: '下载位置、梯度与消息实验包', exact: true }).click()
      ])
      if (await download.failure() || download.suggestedFilename() !== 'dsa-reader.zip') throw Error('wrong archive')
      await download.saveAs(work + '/dsa-reader.zip')
    } else {
      await position.selectOption('0')
      await decode.focus()
      await decode.press('Space')
      if (JSON.stringify((await readCase()).slots) !== '[0]') throw Error('keyboard decode')
      await decode.press('Space')
      if (JSON.stringify((await readCase()).slots) !== '[0,null]') throw Error('keyboard prefill')
    }
    await main.locator('summary').filter({ hasText: '翻到第 22 页表 9 核对' }).click()
    await main.locator('details[open]').filter({ hasText: '9.3 个百分点' }).waitFor()
    await visit('')
    await page.getByRole('button', { name: '搜索教程' }).click()
    const search = page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill('二月赛该抄哪个数')
    const hit = search.locator('a.result').filter({ hasText: '二月赛该抄哪个数' }).first()
    await hit.focus()
    await hit.press('Enter')
    await page.waitForURL(base + article + '#which-contest')
    const para = main.locator('p').filter({ hasText: '先在首页图例里找到' }).first()
    await para.waitFor()
    await page.getByRole('button', { name: '收藏本篇', exact: true }).click()
    await para.evaluate(el => {
      const r = el.getBoundingClientRect()
      window.scrollBy({ top: r.top + r.height * .25 - 128, behavior: 'instant' })
    })
    await page.waitForFunction(() => {
      const s = JSON.parse(localStorage.getItem('llm0-reading-bookmark:' + location.pathname) || 'null')
      return s?.position?.heading === 'which-contest' && s.position.tag === 'P' && Math.abs(s.scrollY - scrollY) < 2
    })
    const before = (await para.boundingBox()).y
    await visit('reading')
    const library = page.locator('.reading-library')
    await library.locator('ol a').filter({ hasText: '第一行为什么有两个候选' }).click()
    await page.waitForFunction(y => {
      const p = [...document.querySelectorAll('main p')].find(el => el.textContent.includes('先在首页图例里找到'))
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
