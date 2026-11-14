async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/label-mixture')
  const root = page.getByRole('region',{name:'印章配比实验'})
  const metricSelect = root.getByRole('combobox',{name:'怎样评分'})
  const quarters = root.getByRole('combobox',{name:'训练份数（票根／借书卡／展签）'})
  const choices = await quarters.locator('option').evaluateAll(options => options.map(o => o.value))
  for (const width of [320,390]) {
    await page.setViewportSize({width,height:900})
    const readable = await root.locator('.mixture-loss td').evaluateAll(cells => cells.every(cell => {
      const digits = document.createRange()
      digits.selectNodeContents(cell)
      return digits.getClientRects().length === 1 && cell.scrollWidth <= cell.clientWidth + 1
        && getComputedStyle(cell, '::before').content === '"' + cell.dataset.label + '"'
    }))
    if (!readable) throw Error('A narrow-screen number or its label was clipped at ' + width)
  }
  for (const summary of await root.locator('details summary').all()) await summary.press('Enter')
  const states = []
  for (const metric of ['macro','worst','micro']) {
    await metricSelect.selectOption(metric)
    for (const key of choices) {
      await quarters.selectOption(key)
      const rendered = await root.evaluate(el => ({
        rank: el.querySelector('.mixture-rank').innerText,
        table: Array.from(el.querySelectorAll('.mixture-loss tbody tr'), row => Array.from(row.cells,c => c.innerText)),
        probabilities: Array.from(el.querySelectorAll('.mixture-probs p'),p => p.innerText),
        counts: Array.from(el.querySelectorAll('.mixture-input p'),p => Array.from(p.querySelectorAll('strong,span'),n => n.innerText.trim())),
        open: Array.from(el.querySelectorAll('details'),d => d.open)
      }))
      states.push({metric,key,...rendered})
    }
  }
  return states
}
