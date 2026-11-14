async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/strip-block-search')
  const root = page.getByRole('region',{name:'纸带工序实验'})
  const length = root.getByRole('combobox',{name:'部署纸带长度'})
  const budget = root.getByRole('combobox',{name:'能保留几个历史数'})
  const selection = root.getByRole('combobox',{name:'检查保留的四道工序'})
  const choices = await selection.locator('option').evaluateAll(opts => opts.map(o => o.value))
  await root.locator('summary').press('Enter')
  const groups = []
  for (const n of [4,8,16]) {
    await length.selectOption(String(n))
    for (const cap of [0,2,9,10,17,18,33,34]) {
      await budget.selectOption(String(cap))
      const summary = await root.evaluate(el => ({
        count:el.querySelector('.strip-count').innerText, winners:[...el.querySelectorAll('.strip-winners dd')].map(d => d.innerText)
      }))
      const rows = []
      for (const key of choices) {
        await selection.selectOption(key)
        const values = await root.evaluate(el => {
          const lines = selector => [...el.querySelectorAll(selector)].map(x=>x.innerText)
          return {cost:el.querySelector('.strip-cost').innerText,metrics:lines('.strip-metrics dd'),
            slots:lines('.strip-slots li'),singles:lines('.strip-singles li'),open:el.querySelector('details').open}
        })
        rows.push({key,...values})
      }
      groups.push({n,cap,rows,...summary})
    }
  }
  return groups
}
