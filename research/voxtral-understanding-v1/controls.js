async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/chime-blocks')
  const root = page.getByRole('region', {name: '提示音与音频位置'})
  const cases = root.getByRole('combobox', {name: '录音组合', exact: true})
  const tasks = root.getByRole('combobox', {name: '处理任务', exact: true})
  const rows = [], played = {}
  for (const name of await cases.locator('option').evaluateAll(opts => opts.map(o => o.value))) {
    await cases.selectOption(name)
    const audio = root.locator('audio')
    const names = []
    for (const el of await audio.all()) {
      const src = await el.getAttribute('src')
      const file = src.split('/').at(-1)
      if (!played[file]) {
        const observation = await el.evaluate(async media => {
          const response = await fetch(media.src)
          if (!response.ok) throw Error('WAV HTTP '+response.status)
          const bytes = await response.arrayBuffer()
          const hash = await crypto.subtle.digest('SHA-256', bytes)
          media.muted = true
          await media.play()
          const start = performance.now()
          while (media.currentTime === 0 && performance.now() - start < 3000)
            await new Promise(resolve => setTimeout(resolve, 30))
          const result = {duration: media.duration, time: media.currentTime, error: media.error?.code ?? null,
            hash: [...new Uint8Array(hash)].map(n => n.toString(16).padStart(2, '0')).join('')}
          media.pause()
          return result
        })
        if (!(observation.time > 0) || observation.error) throw Error(JSON.stringify(observation))
        played[file] = observation
      }
      names.push(file)
    }
    for (const mode of ['chat','transcribe']) {
      await tasks.selectOption(mode)
      rows.push({name, mode, names, clips: await root.locator('.clip p').allTextContents(),
        results: await root.locator('.chime-result p').allTextContents()})
    }
  }
  return {rows, played}
}
