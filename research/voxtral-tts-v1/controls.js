async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/codec-packing')
  const root = page.getByRole('region', {name:'声音码本打包实验'})
  const frames = root.getByRole('combobox', {name:'音频帧数'})
  const mode = root.getByRole('combobox', {name:'编号写法'})
  const probe = root.getByRole('combobox', {name:'首帧首个声学值'})
  const rows = []
  for (const count of [0,1,2,7,8,13,25,125]) {
    await frames.selectOption(String(count))
    if (await probe.isDisabled() !== (count === 0)) throw Error('Unexpected probe state')
    for (const format of ['fields','rank']) {
      await mode.selectOption(format)
      for (const value of count ? [-0.2,-0.02,0.01,0.02,0.2] : [null]) {
        if (count) await probe.selectOption(String(value))
        const text = await root.locator('.codec-result p').allTextContents()
        const waiting = page.waitForEvent('download')
        await root.getByRole('button', {name:'保存这组编号'}).click()
        const download = await waiting
        const file = 'payload-' + rows.length + '.bin'
        await download.saveAs('.references/voxtral-tts-pages/'+file)
        if (await download.failure() !== null) throw Error('Download failed')
        rows.push({count,format,value,text,file,filename:download.suggestedFilename()})
      }
    }
  }
  return rows
}
