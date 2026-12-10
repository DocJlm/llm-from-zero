async page => {
  const home = 'http://127.0.0.1:4270/llm-from-zero/zh-cn/'
  const main = page.locator('main .vp-doc')
  const model = 'models/gpt4-to-omni', paper = 'papers/gpt4-scaling'
  const observed = [], errors = []
  page.on('pageerror', error => errors.push(error.message))
  for (const width of [320, 1280]) {
    await page.setViewportSize({width,height:900})
    async function checkArticle(path, heading) {
      await page.waitForURL(url => url.pathname === new URL(home + path).pathname)
      await main.locator(heading).waitFor()
      const sizes = []
      for (const size of [16,19,22]) {
        const actual = await page.evaluate(size => {
          document.documentElement.style.setProperty('--ev-doc-font-size', size + 'px')
          return [document.documentElement.scrollWidth, getComputedStyle(document.querySelector('main .vp-doc p')).fontSize]
        },size)
        if (actual[0] !== width || actual[1] !== size+'px') throw Error(path + ' layout ' + JSON.stringify(actual))
        sizes.push(actual)
      }
      await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
      return sizes
    }
    async function search(query, path, anchor) {
      await page.goto(home)
      await page.getByRole('button',{name:'搜索教程'}).click()
      const box = page.locator('.VPLocalSearchBox')
      await box.locator('input[type=search]').fill(query)
      const hit = box.locator('a.result').filter({hasText:query}).first()
      await hit.click()
      await page.waitForURL(home+path+'#'+anchor)
    }
    await search('绿点有没有参与拟合',paper,'loss-fit')
    const paperSizes = await checkArticle(paper,'#log-pass')
    if (!(await main.locator('pre').first().innerText()).includes('mean(log(p)')) throw Error('missing scaling calculation')
    await main.getByRole('link',{name:'从训练报告走到 GPT‑4o'}).click()
    const modelSizes = await checkArticle(model,'#voice-wait')
    await search('平均 320 毫秒',model,'voice-wait')
    const example = main.locator('pre').first()
    if (!(await example.innerText()).includes('ceil(0.95')) throw Error('missing latency calculation')
    await main.getByRole('link',{name:'多模态证据助手实验'}).click()
    await page.waitForURL(home+'labs/multimodal-evidence-assistant#transcript-reader')
    await page.goto(home+'models/gpt-early')
    await main.getByRole('link',{name:'GPT‑4 到 GPT‑4o 的语音交接例子'}).click()
    await page.waitForURL(home+model)
    await page.goto(home+'papers/gpt-3')
    await main.getByRole('link',{name:'GPT-4 报告的两张外推图'}).click()
    await page.waitForURL(home+paper)
    observed.push({width,paperSizes,modelSizes,searches:2,lab:'multimodal-evidence-assistant#transcript-reader',
                   earlier:['models/gpt-early','papers/gpt-3']})
  }
  if (errors.length) throw Error(errors.join('\n'))
  return {observed,errors}
}
