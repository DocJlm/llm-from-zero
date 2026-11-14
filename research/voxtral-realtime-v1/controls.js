async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/stream-tail')
  const root = page.getByRole('region', { name: '实时字幕末包实验' })
  const length = root.getByRole('combobox', {name:'录音采样点'})
  const delay = root.getByRole('combobox', {name:'目标延迟'})
  const packet = root.getByRole('combobox', {name:'发包方式'})
  const extend = root.getByRole('checkbox', {name:'结束前用静音补齐末窗'})
  const rows = []
  for (const samples of [8999,9000,9001,10279,10280,16001]) {
    await length.selectOption(String(samples))
    for (const ms of [240,480,960,2400]) {
      await delay.selectOption(String(ms))
      for (const name of ['20ms','uneven','4096bytes']) {
        await packet.selectOption(name)
        for (const active of [false,true]) {
          await extend.setChecked(active)
          const text = await root.locator('.stream-result p').allTextContents()
          const percent = await root.locator('.marker span').evaluate(e => parseFloat(e.style.width))
          rows.push({samples,ms,name,active,text,percent})
        }
      }
    }
  }
  return rows
}
