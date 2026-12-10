async page => {
  const root = 'http://127.0.0.1:4268/llm-from-zero/zh-cn/'
  const cases = [
    ['只换掉测试文本','course/07-first-training/reading-training-results#changed-test-text','first-training.zip'],
    ['哪些题的结果变了','course/17-independent-research/reading-research-evidence#paired-margins','evidence-reading-v1.zip'],
    ['绿点有没有参与拟合','papers/gpt4-scaling#loss-fit',null],
    ['平均 320 毫秒','models/gpt4-to-omni#voice-wait',null]
  ]
  const visits = [], errors = []
  page.on('pageerror',e=>errors.push(e.message))
  for (const width of [320,1280]) {
    await page.setViewportSize({width,height:900})
    for (const [query,slug,filename] of cases) {
      await page.goto(root)
      await page.getByRole('button',{name:'搜索教程'}).click()
      const box = page.locator('.VPLocalSearchBox')
      await box.locator('input[type=search]').fill(query)
      await box.locator('a.result').filter({hasText:query}).first().click()
      await page.waitForURL(root+slug)
      await page.locator('#'+slug.split('#')[1]).waitFor()
      if (await page.evaluate(()=>document.documentElement.scrollWidth) !== width) throw Error('page overflow '+slug)
      if (filename) {
        const link = page.locator('main .vp-doc a[href$="/'+filename+'"]').first()
        const [download] = await Promise.all([page.waitForEvent('download'),link.click()])
        if (download.suggestedFilename()!==filename || await download.failure()) throw Error('download '+filename)
        await download.saveAs('tmp/staged-omni-'+width+'-'+filename)
      }
      visits.push({width,query,slug,filename})
    }
  }
  if (errors.length) throw Error(errors.join('\n'))
  return {visits,errors}
}
