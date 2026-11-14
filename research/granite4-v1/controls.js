async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/hybrid-history')
  const root = page.getByRole('region',{name:'Granite 历史缓存实验'})
  const pick = name => root.getByRole('combobox',{name})
  const states = []
  for (const length of [0,1,7,8,512,528,529,530,4096,65536,131072]) {
    await pick('每条对话的位置数').selectOption(String(length))
    for (const batch of [1,2,8]) {
      await pick('并行对话数').selectOption(String(batch))
      for (const width of [2,4]) {
        await pick('每个元素的字节数').selectOption(String(width))
        const state = await root.evaluate(el => ({
          gap:el.querySelector('.history-gap').innerText,
          models:[...el.querySelectorAll('.history-row')].map(row=>({
            name:row.querySelector('strong').innerText,
            labels:[...row.querySelectorAll('dt')].map(n=>n.innerText),
            values:[...row.querySelectorAll('dd')].map(n=>n.innerText),
            bars:[...row.querySelectorAll('.history-track span')].map(n=>parseFloat(n.style.width))
          }))
        }))
        states.push({length,batch,width,...state})
      }
    }
  }
  return states
}
