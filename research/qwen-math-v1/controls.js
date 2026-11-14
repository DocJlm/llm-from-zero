async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/whole-boxes')
  await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  const root = page.getByRole('region',{name:'装箱与平均数实验'})
  const select = name => root.getByRole('combobox',{name})
  await root.locator('summary').press('Enter')
  const states = []
  for (const task of ['boxes','mean']) {
    await select('题目').selectOption(task)
    for (const language of ['en','zh']) {
      await select('原题语言').selectOption(language)
      for (const budget of ['128','256']) {
        await select('最多生成').selectOption(budget)
        for (const rule of ['exact_numeric','literal_match']) {
          await select('评分规则').selectOption(rule)
          const text = await root.evaluate(node => Object.fromEntries(
            ['prompt','value','target','score','output','prefix','totals p'].map(key =>
              [key,node.querySelector('.box-' + key).textContent.trim()])))
          states.push({id:task+'_'+language,budget,rule,text})
        }
      }
    }
  }
  return states
}
