async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/answer-order')
  const root = page.getByRole('region', { name: '回答顺序实验' })
  const select = name => root.getByRole('combobox', { name })
  await page.waitForFunction(() => Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  await root.locator('summary').press('Enter')
  const records = []
  for (const prompt of ['cups','hours']) {
    await select('题目').selectOption(prompt)
    for (const left of 'ABCD') {
      for (const right of 'ABCD') {
        await select('左边的回答').selectOption(left)
        await select('右边的回答').selectOption(right)
        const data = await root.evaluate(e => Object.fromEntries(
          ['instruction','left-answer','right-answer','pair-verdict','pair-heads','pair-reverse','scalar-scores','reference']
            .map(name => [name, e.querySelector('.' + name).textContent.trim()])))
        const swap = root.getByRole('button', { name: '交换左右回答' })
        data.swapDisabled = await swap.isDisabled()
        if (!data.swapDisabled) await swap.press('Enter')
        data.swapped = [await select('左边的回答').inputValue(), await select('右边的回答').inputValue()]
        data.swappedScore = await root.locator('.pair-verdict strong').innerText()
        records.push({ prompt, left, right, data })
      }
    }
  }
  const ranks = []
  for (const prompt of ['cups','hours']) {
    await select('题目').selectOption(prompt)
    for (const rule of ['net','wins']) {
      await select('四个回答怎样排名').selectOption(rule)
      ranks.push({ prompt, rule, result: await root.locator('.pair-ranking li').allInnerTexts() })
    }
  }
  return { records, ranks }
}
