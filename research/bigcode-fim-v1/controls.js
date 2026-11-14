async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/code-hole')
  await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  const root = page.getByRole('region',{name:'代码填空实验'})
  const select = name => root.getByRole('combobox',{name})
  await root.locator('summary').press('Enter')
  const encodings=[], handmade=[], generations=[]
  for (const task of ['keep','flag']) {
    await select('任务').selectOption(task)
    for (const model of ['santacoder','starcoder2-3b']) {
      await select('分词器').selectOption(model)
      for (const delimiter of ['-','_']) {
        await select('标记拼写').selectOption(delimiter)
        encodings.push({task,model,delimiter,prompt:await root.locator('.hole-prompt').textContent(),
          count:await root.locator('.hole-count').innerText(),ids:await root.locator('.hole-ids').innerText(),
          names:await root.locator('.hole-markers dt').allInnerTexts(),markers:await root.locator('.hole-markers dd').allInnerTexts()})
      }
    }
    for (const patch of ['keep','flag']) {
      await select('填回文件的手写候选').selectOption(patch)
      handmade.push({task,patch,file:await root.locator('.hole-file').textContent(),
        results:await root.locator('.hole-results li').allInnerTexts()})
    }
    for (const mode of ['native','misspelled','prefix']) {
      await select('StarCoder2-3B 量化模型的实际生成输入').selectOption(mode)
      generations.push({task,mode,line:await root.locator('.hole-output').textContent(),
        score:await root.locator('.hole-score').innerText(),results:await root.locator('.hole-generated-results li').allInnerTexts()})
    }
  }
  return {encodings,handmade,generations}
}
