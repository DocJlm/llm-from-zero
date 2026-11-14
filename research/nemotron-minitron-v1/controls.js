async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/label-channel-pruning')
  const root = page.getByRole('region',{name:'标签通道实验'})
  const batch = root.getByRole('combobox',{name:'用哪批标签校准'})
  const channels = root.getByRole('combobox',{name:'保留哪些通道'})
  const sample = root.getByRole('combobox',{name:'查看哪张验证标签'})
  const step = root.getByRole('checkbox',{name:'用六张训练标签更新一步'})
  const choices = await channels.locator('option').evaluateAll(opts => opts.map(o => o.value))
  await root.locator('summary').press('Enter')
  const groups = []
  for (const mode of ['horizontal','vertical']) {
    await batch.selectOption(mode)
    for (const choice of choices) {
      await channels.selectOption(choice)
      for (const recovered of [false,true]) {
        await step.setChecked(recovered)
        const samples = []
        for (let i=0; i<5; i++) {
          await sample.selectOption(String(i))
          samples.push(await root.evaluate(el => ({
            input:el.querySelector('.prune-sample').innerText,
            probabilities:Array.from(el.querySelectorAll('tbody tr'),r => Array.from(r.cells,c => c.innerText)),
            losses:Array.from(el.querySelectorAll('.prune-loss dd'),n => n.innerText)
          })))
        }
        const values = await root.evaluate(el => {
          const lines = selector => Array.from(el.querySelectorAll(selector), n => n.innerText)
          return {selection:el.querySelector('.prune-selection').innerText,means:el.querySelector('.prune-means').innerText,
            up:lines('.prune-up li'),down:lines('.prune-down li'),open:el.querySelector('details').open}
        })
        groups.push({mode,choice,recovered,samples,...values})
      }
    }
  }
  for (const width of [320,390]) {
    await page.setViewportSize({width,height:900})
    const good = await root.locator('tbody td').evaluateAll(cells=>cells.every(cell=>{
      const range=document.createRange()
      range.selectNodeContents(cell)
      return range.getClientRects().length===1 && cell.scrollWidth<=cell.clientWidth+1
    }))
    if (!good) throw Error('Narrow probability cells at '+width)
  }
  return groups
}
