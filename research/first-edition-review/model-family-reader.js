async page => {
  const labs = ["deepseek-mechanisms","mimo-evidence","mimo-v2-flash","constitutional-feedback","qwen3","kimi-linear","kimi-k2","kimi-k3","gemma-history","gemma-3n","gemma-4","gemini","llama-supervision","llama-routing","olmo-training","olmo-rl"]
  const runs = []
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  const check = (pass, context) => { if (!pass) throw Error(JSON.stringify(context)) }
  for (const port of [4282, 4283]) {
    const base = 'http://127.0.0.1:' + port + '/llm-from-zero/'
    const archivePath = 'labs/model-family-experiments/model-family-experiments.zip'
    for (const width of [320, 1280]) {
      await page.setViewportSize({width, height: 900})
      for (const slug of labs) {
        await page.goto(base + 'zh-cn/labs/' + slug)
        await page.waitForFunction(() => Boolean(document.querySelector('#app')?.__vue_app__))
        const link = page.locator('main .vp-doc a', {hasText: '模型家族实验包'})
        check(await link.count() === 1 && await link.evaluate(a => a.href) === base + archivePath, slug)
        await link.scrollIntoViewIfNeeded()
        const bounds = await link.boundingBox()
        check(bounds && bounds.x >= 0 && bounds.width > 0 && bounds.x + bounds.width <= width + 1, {slug, width, bounds})
        const [file] = await Promise.all([page.waitForEvent('download'), link.click()])
        check(await file.failure() === null && file.suggestedFilename() === 'model-family-experiments.zip', slug)
        runs.push({port, width, slug, filename: file.suggestedFilename()})
        await file.delete()
      }
      await page.goto(base + 'zh-cn/resources/#site-credits')
      await page.getByRole('link', {name:'代码来源与修改说明',exact:true}).click()
      await page.waitForURL('**/kernel-tiles#triton-sources')
      check(await page.locator('h3#triton-sources').count() === 1, 'source anchor')
      const notice = page.getByRole('link', {name:'Triton 原始 MIT 许可全文',exact:true})
      check(await notice.evaluate(a => a.href) === base + 'notices/Triton-MIT.txt', 'chapter notice')
      await notice.click()
      await page.waitForURL('**/notices/Triton-MIT.txt')
      const license = await page.locator('body').innerText()
      check(license.includes('Copyright 2018-2020 Philippe Tillet') && license.includes('Copyright 2020-2022 OpenAI'), 'copyright')
    }
  }
  check(errors.length === 0, errors)
  return {downloads: runs, license_navigation: 4, errors}
}
