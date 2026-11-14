async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/patch-budget')
  await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  const root = page.getByRole('region', {name:'图块预算实验'})
  const image = root.getByRole('combobox', {name:'原图'})
  const cap = root.getByRole('combobox', {name:'图块上限'})
  await image.waitFor()
  const slider = root.getByRole('slider')
  const last = root.getByRole('button', {name:'最后一个图块'})
  const padding = root.getByRole('button', {name:'第一行补齐'})
  const addresses = async () => [await slider.inputValue(), await root.locator('.patch-address').innerText()]
  const states = []
  for (const id of await image.locator('option').evaluateAll(opts=>opts.map(o=>o.value))) {
    for (const maximum of [2048,3600]) {
      await image.selectOption(id)
      await cap.selectOption(String(maximum))
      const notes = [await addresses()]
      await slider.press('ArrowRight')
      notes.push(await addresses())
      await slider.press('End')
      notes.push(await addresses())
      await last.click()
      notes.push(await addresses())
      const disabled = await padding.isDisabled()
      if (!disabled) { await padding.click(); notes.push(await addresses()) }
      await slider.press('Home')
      notes.push(await addresses())
      const diagram = await root.locator('.patch-grid').evaluate(e=>({
        ratio:e.style.aspectRatio, spacing:e.style.backgroundSize,
        aspect:e.clientWidth/e.clientHeight
      }))
      states.push({id,maximum,notes,disabled,diagram,
        estimate:await root.locator('.patch-budget-line').innerText(),
        grid:await root.locator('figcaption').innerText(),
        memory:await root.locator('.patch-memory').innerText()})
    }
  }
  return states
}
