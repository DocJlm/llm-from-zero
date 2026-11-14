async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/gallery-labels')
  const root = page.getByRole('region', {name:'展签判定实验'})
  const select = name => root.getByRole('combobox', {name})
  const result = []
  for (const question of ['made','room']) {
    await select('要核实什么').selectOption(question)
    for (const threshold of [.25,.5,.75,.95]) {
      await select('判为“是”的阈值').selectOption(String(threshold))
      for (const equal of [false,true]) {
        await select('得分等于阈值时').selectOption({label:equal?'判是':'判否'})
        const state = await root.evaluate(el => ({
          questionText:el.querySelector('.gallery-question').innerText,
          cards:[...el.querySelectorAll('.gallery-cards li')].map(li=>[...li.children].map(n=>n.innerText)),
          summary:[...el.querySelectorAll('.gallery-results p')].map(n=>n.innerText)
        }))
        result.push({question,threshold,equal,...state})
      }
    }
  }
  return result
}
