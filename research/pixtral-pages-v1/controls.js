async page => {
  const errors = [], samples = []
  page.on('pageerror', e => errors.push(e.message))
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/seat-map-packing')
  const lab = page.getByRole('region',{name:'双图座位实验'})
  await lab.waitFor()
  await page.waitForFunction(() => Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  for (const order of ['AB','BA']) {
    await lab.getByLabel('图片顺序').selectOption(order)
    for (const window of [31,32,33]) {
      await lab.getByLabel('窗口位置').selectOption(String(window))
      for (const occupied of [false,true]) {
        await lab.getByLabel('B 全部占用').setChecked(occupied)
        for (const extra of [false,true]) {
          await lab.getByLabel('第一轮多报一个').setChecked(extra)
          const values = await lab.evaluate(n=>({
            captions:[...n.querySelectorAll('figcaption')].map(v=>v.textContent),
            alt:[...n.querySelectorAll('[role=img]')].map(v=>v.getAttribute('aria-label')),
            openSeats:[...n.querySelectorAll('[role=img]')].map(v=>[...v.children].filter(c=>c.textContent==='○').length),
            readout:[...n.querySelector('output').children].map(v=>v.textContent)
          }))
          samples.push({order,window,occupied,extra,...values})
        }
      }
    }
  }
  return {samples,errors}
}
