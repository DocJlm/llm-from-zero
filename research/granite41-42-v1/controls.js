async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/reading-room-turns')
  const root = page.getByRole('region',{name:'阅览室对话模板实验'})
  for (const toggle of await root.locator('details summary').all()) await toggle.press('Enter')
  const states = []
  for (const stage of ['question','after-tool']) {
    await root.getByRole('combobox',{name:'对话停在哪里'}).selectOption(stage)
    for (const mode of ['default','low','direct']) {
      await root.getByRole('combobox',{name:'回答方式'}).selectOption(mode)
      for (const keep of [false,true]) {
        await root.getByRole('checkbox',{name:'保留上一轮的过程标记'}).setChecked(keep)
        for (const prefix of [false,true]) {
          await root.getByRole('checkbox',{name:'加上下一条助手前缀'}).setChecked(prefix)
          const versions = await root.locator('.room-version').evaluateAll(cards=>cards.map(el=>({
            title:el.querySelector('strong').innerText, count:el.querySelector('p').innerText,
            values:[...el.querySelectorAll('dd')].map(n=>n.innerText),
            text:el.querySelector('.room-text pre').textContent,
            ids:el.querySelector('.room-ids pre').innerText.split(' ').map(Number),
            open:[...el.querySelectorAll('details')].every(d=>d.open)
          })))
          states.push({stage,mode,keep,prefix,versions})
        }
      }
    }
  }
  return states
}
