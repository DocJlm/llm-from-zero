async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/document-blocks')
  const root = page.getByRole('region', { name: '预约牌区域与词框对照' })
  await root.waitFor()
  const region = root.getByRole('combobox', { name: '查看区域', exact: true })
  const toggle = root.getByRole('checkbox', { name: '显示识别词框' })
  const samples = [], cases = [], images = []
  for (const index of [0, 1]) {
    await root.getByRole('combobox', { name: '预约牌', exact: true }).selectOption(String(index))
    const img = root.locator('img')
    images.push(await img.evaluate(async e => {
      await e.decode()
      const bytes = await (await fetch(e.currentSrc)).arrayBuffer()
      const digest = await crypto.subtle.digest('SHA-256', bytes)
      return {width: e.naturalWidth, height: e.naturalHeight,
        sha256: [...new Uint8Array(digest)].map(b => b.toString(16).padStart(2, '0')).join('')}
    }))
    for (const key of ['header', 'title', 'day', 'time', 'table']) {
      await region.selectOption(key)
      for (const show of [true, false]) {
        await toggle.setChecked(show)
        const measured = await root.evaluate(el => {
          const board = el.querySelector('img').getBoundingClientRect()
          function box(node) {
            const r = node.getBoundingClientRect()
            return [r.left - board.left, r.top - board.top, r.right - board.left, r.bottom - board.top]
              .map((n, i) => Math.round(n * (i % 2 ? 320 / board.height : 480 / board.width)))
          }
          return {region: box(el.querySelector('.region-frame')),
            words: [...el.querySelectorAll('.word-frame')].map(box),
            transcription: el.querySelector('.transcription').innerText.trim()}
        })
        samples.push({index, key, show, ...measured})
      }
    }
  }
  const controls = root.getByRole('combobox', { name: '改动结构记录', exact: true })
  for (const name of await controls.locator('option').evaluateAll(opts => opts.map(o => o.value))) {
    await controls.selectOption(name)
    cases.push({name, summary: await root.locator('.case-result p').allTextContents(),
      errors: await root.locator('.case-result li').allTextContents()})
  }
  return {images, samples, cases}
}
