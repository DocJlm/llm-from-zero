async page => {
  const { base, work } = __CONFIG__
  const paper = 'papers/swe-test-scope'
  const lab = 'labs/repair-submissions'
  const unit = 'course/10-finetuning/'
  const rows = unit + 'small-sft-training'
  const labels = unit + 'chat-templates-and-labels'
  const lora = unit + 'lora-low-rank-updates'
  const routes = [
    [lora, '回答的第一项由哪一格预测', labels, 'lost-target'],
    [labels, '双轮对话怎样保留两次回答', rows, 'two-replies'],
    [rows, '只用标准库的纸条练习', labels, 'lost-target'],
    ['models/claude-repairs', '用固定文件核对这 44 格', lab, 'trace-output'],
    ['course/14-evaluation-reliability/scoring-text-and-code', 'Lab165 的十项测试清单', lab, 'ten-names'],
    [paper, 'Lab165 给十个名字逐一点名', lab, 'ten-names']
  ]
  const main = page.locator('main .vp-doc')
  const panel = main.getByRole('region', { name: '十个测试名怎样计分' })
  const choice = panel.getByLabel('选择一份记录')
  const cases = [], layouts = [], errors = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', msg => { if (/hydration.*mismatch/i.test(msg.text())) errors.push(msg.text()) })
  async function visit(path) {
    await page.goto(base + path)
    await page.waitForFunction(() => Boolean(document.querySelector('#app')?.__vue_app__))
  }
  async function download(label, name) {
    const [file] = await Promise.all([
      page.waitForEvent('download'),
      main.getByRole('link', {name: label, exact:true}).click()
    ])
    if (await file.failure() || file.suggestedFilename() !== name+'.zip') throw Error(name)
    await file.saveAs(work+'/'+name+'.zip')
  }
  async function record() {
    return panel.evaluate(node => {
      const text = s => node.querySelector(s).textContent.trim()
      const state = node.querySelector('[data-case]').dataset.case
      const log = [...node.querySelectorAll('.log')].map(x => x.textContent).join('')
      const score = [...node.querySelectorAll('.grade')].map(x => x.textContent).join('')
      const labels = {archive:'缺'.repeat(10), MISSING:'缺', SKIPPED:'跳', all_skipped:'跳'.repeat(10),
                      FAILED:'败', ERROR:'错', XFAIL:'预', PASSED:'过'}
      if (labels[state].padEnd(10,'过') !== log) throw Error('unexpected status: '+log)
      const graded = log.replace(/[缺败错]/g, '败').replace(/预/g, '过').replace(/跳/g, '除')
      if (graded !== score) throw Error('graded '+score+' vs '+graded)
      const counts = [...node.querySelectorAll('[data-count]')].map(n => Number(n.textContent))
      if ('过败除'.split('').some((mark,i) => counts[i] !== score.split(mark).length-1)) throw Error('counts')
      const [passed,failed,omitted] = counts
      const denominator = passed+failed
      const ratio = denominator ? passed+' / '+denominator : '分母为 0，返回 1'
      const logged = Number(text('.intro').match(/(\d+) \/ 10/)[1])
      if (ratio !== text('.decision strong') || logged !== 10-(log.split('缺').length-1)) throw Error('summary')
      const source = text('.intro').includes('构造对照') ? 'constructed' : 'historical'
      if (!text('.note')) throw Error('empty explanation')
      return {state,source,logged,passed,failed,omitted,denominator,resolved:text('.decision span').endsWith('已解决')}
    })
  }

  for (const width of [320,390,1280]) {
    await page.setViewportSize({width, height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    for (const [path, link, to, hash] of routes) {
      await visit(path)
      if (await page.evaluate(() => document.documentElement.scrollWidth>innerWidth)) throw Error('wide '+path)
      if (width===390 && path===rows) await download('下载两份原实验的检查程序','shift-reload')
      await main.getByRole('link',{name:link,exact:true}).click()
      await page.waitForURL(base+to+'#'+hash)
      await main.locator('#'+hash).waitFor()
    }
    await panel.waitFor()
    const sizes = []
    for (const size of [16,19,22]) {
      await choice.selectOption('all_skipped')
      const actual = await panel.evaluate((node,size) => {
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        const overflow = [...node.querySelectorAll('label,select,.display,.intro,.ledger,.cell,.note,.decision,.summary')]
          .filter(el => el.scrollWidth>el.clientWidth+1).map(el => el.className||el.tagName)
        return { text:getComputedStyle(document.querySelector('main .vp-doc p')).fontSize,
          control:getComputedStyle(node.querySelector('select')).fontSize,
          page:document.documentElement.scrollWidth, overflow }
      },size)
      if (actual.text!==size+'px' || actual.control!==size+'px' || actual.page!==width || actual.overflow.length)
        throw Error('overflow '+JSON.stringify(actual))
      sizes.push(actual)
    }
    await page.evaluate(() => document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await choice.selectOption(width===320?'SKIPPED':width===390?'all_skipped':'archive')
    await panel.screenshot({path:work+'/ledger-'+width+'.png'})
    await choice.selectOption('archive')
    if (width===390) {
      for (const key of ['archive','MISSING','SKIPPED','all_skipped','FAILED','ERROR','XFAIL','PASSED']) {
        await choice.selectOption(key)
        cases.push(await record())
      }
      await download('下载评分记录实验包','scoring-evidence')
    } else {
      await choice.focus()
      for (const n of [10,9,0]) {
        await choice.press('ArrowDown')
        if ((await record()).denominator !== n) throw Error('keyboard '+n)
      }
    }
    await main.locator('summary').filter({hasText:'全部跳过'}).click()
    await main.locator('details[open]').filter({hasText:'没有有效结果'}).waitFor()
    await main.getByRole('link',{name:'求根题真正计分的断言',exact:true}).click()
    await page.waitForURL(base+paper+'#scored-line')
    await visit('')
    await page.getByRole('button', { name: '搜索教程' }).click()
    const search = page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill('真正计分的那一行')
    const hit = search.locator('a.result').filter({ hasText: '真正计分的那一行' }).first()
    await hit.focus()
    await hit.press('Enter')
    await page.waitForURL(base + paper + '#scored-line')
    const para = main.locator('p').filter({ hasText: '第 507 至 508 行' }).first()
    await para.waitFor()
    await page.getByRole('button', { name: '收藏本篇', exact: true }).click()
    await para.evaluate(el => {
      const r = el.getBoundingClientRect()
      window.scrollBy({ top: r.top + r.height * .25 - 128, behavior: 'instant' })
    })
    await page.waitForFunction(() => {
      const s = JSON.parse(localStorage.getItem('llm0-reading-bookmark:' + location.pathname) || 'null')
      return s?.position?.heading === 'scored-line' && s.position.tag === 'P' && Math.abs(s.scrollY - scrollY) < 2
    })
    const before = (await para.boundingBox()).y
    await visit('reading')
    const library = page.locator('.reading-library')
    await library.locator('ol a').filter({ hasText: '修好了为什么还会扣分' }).click()
    await page.waitForFunction(y => {
      const p = [...document.querySelectorAll('main p')].find(el => el.textContent.includes('第 507 至 508 行'))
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
