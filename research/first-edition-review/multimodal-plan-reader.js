async page => {
  const slugs = ['video-generation', 'unified-multimodal', 'multimodal-evidence-assistant']
  const visits = []
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  for (const port of [4284, 4285]) {
    const base = 'http://127.0.0.1:' + port + '/llm-from-zero/'
    for (const width of [320, 1280]) {
      await page.setViewportSize({width, height:900})
      for (const slug of slugs) {
        await page.goto(base + 'zh-cn/labs/' + slug)
        await page.waitForFunction(() => Boolean(document.querySelector('#app')?.__vue_app__))
        const article = page.locator('main .vp-doc')
        const link = article.getByRole('link', {name:'多模态实验的计划与定位包',exact:true})
        if (await link.evaluate(a => a.href) !== base + 'labs/multimodal-plan-inputs/multimodal-plan-inputs.zip') throw Error(slug)
        await link.scrollIntoViewIfNeeded()
        const bounds = await link.boundingBox()
        if (!bounds || bounds.width < 1 || bounds.x < 0 || bounds.x + bounds.width > width + 1) throw Error(slug+' clipped link')
        if (slug === 'multimodal-evidence-assistant') {
          const code = await article.locator('pre').filter({hasText:'probe_locators_v1.py'}).innerText()
          if (!code.includes('build_bundle_v1.py') || code.indexOf('build_bundle_v1.py') >= code.indexOf('probe_locators_v1.py')) throw Error('material build order')
        }
        const [download] = await Promise.all([page.waitForEvent('download'), link.click()])
        if (await download.failure() !== null || download.suggestedFilename() !== 'multimodal-plan-inputs.zip') throw Error(slug+' download')
        visits.push({slug, port, width, filename:download.suggestedFilename()})
        await download.delete()
      }
    }
  }
  if (errors.length) throw Error(JSON.stringify(errors))
  return {visits, errors}
}
