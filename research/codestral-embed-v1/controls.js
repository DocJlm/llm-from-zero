async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/code-file-retrieval')
  const root = page.getByRole('region', {name:'小票文件检索实验'})
  const select = label => root.getByRole('combobox', {name:label})
  const rows = []
  await root.locator('details summary').press('Enter')
  for (const query of ['amount','count','billing-and-display']) {
    await select('要改什么').selectOption(query)
    for (const width of [8,16]) {
      await select('保留的坐标数').selectOption(String(width))
      for (const format of ['float32','binary']) {
        await select('存储方式').selectOption(format)
        for (const k of [1,2,3]) {
          await select('看前几个文件').selectOption(String(k))
          const result = await root.evaluate(el => ({
            chunks:[...el.querySelectorAll('tbody tr')].map(tr=>[...tr.cells].map(td=>td.innerText)),
            files:[...el.querySelectorAll('.file-result li')].map(n=>n.innerText),
            score:el.querySelector('.file-result p:last-child').innerText,
            target:el.querySelector('.ground-truth').innerText, queryText:el.querySelector('.query-text').innerText,
            coordinates:el.querySelector('details p').innerText,
            code:[...el.querySelectorAll('details p code')].map(n=>n.innerText)
          }))
          rows.push({query,width,format,k,...result})
        }
      }
    }
  }
  return rows
}
