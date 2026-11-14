async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/speaker-assignment')
  const root = page.getByRole('region', {name:'包裹交接转写实验'})
  const cases = root.getByRole('combobox', {name:'候选转写'})
  const pairs = root.getByRole('combobox', {name:'试一套配对'})
  const results = []
  for (const name of await cases.locator('option').evaluateAll(list => list.map(e=>e.value))) {
    await cases.selectOption(name)
    if ((await pairs.inputValue())!=='0') throw Error('Pair selection did not reset')
    const count = await pairs.locator('option').count()
    for (let i=0; i<count; i++) {
      await pairs.selectOption(String(i))
      const content = await root.evaluate(el => ({
        referenceTurns: [...el.querySelectorAll('.turns tbody tr')].map(row=>row.cells[0].innerText),
        turns: [...el.querySelectorAll('.turns tbody tr')].map(row=>row.cells[1].innerText),
        columns: [...el.querySelectorAll('.costs thead th')].slice(1).map(n=>n.innerText),
        labels: [...el.querySelectorAll('.costs tbody th')].map(n=>n.innerText),
        matrix: [...el.querySelectorAll('.costs tbody tr')].map(tr=>[...tr.querySelectorAll('td')].map(td=>Number(td.innerText))),
        chosen: [...el.querySelectorAll('.costs tbody tr')].map(tr=>[...tr.querySelectorAll('td')].flatMap((td,j)=>td.matches('.picked')?[j]:[])),
        pairText: el.querySelectorAll('select')[1].selectedOptions[0].textContent,
        totals: [...el.querySelectorAll('.speaker-result p')].map(n=>n.innerText)
      }))
      results.push({name,i,...content})
    }
  }
  return results
}
