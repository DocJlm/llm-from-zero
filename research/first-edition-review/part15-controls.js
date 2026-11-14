async page => {
  const base = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/course/15-applications/'
  const routes = ['organizing-prompts','structured-output','limited-tools','traceable-index','lexical-retrieval','retrieval-vectors','fusion-and-reranking','retrieval-grounded-answers','retrieval-answer-evaluation']
  const states = [], errors = []
  page.on('pageerror',e=>errors.push(e.message))
  for (const route of routes) {
    await page.goto(base+route)
    const link=page.locator('.vp-doc').getByRole('link',{name:'应用与检索实验包'})
    if(await link.count()!==1 || !(await link.getAttribute('href')).endsWith('/application-retrieval/application-retrieval.zip')) throw Error(route)
    if(route===routes[0]){
      const [download]=await Promise.all([page.waitForEvent('download'),link.click()])
      await download.saveAs(ARTIFACT_DIR+'/'+download.suggestedFilename())
    }
  }
  for(const width of [390,1280]){
    await page.setViewportSize({width,height:850})
    await page.goto(base+'structured-output')
    const lab=page.locator('.format-record'), select=lab.getByRole('combobox')
    for(const id of ['plain','json-object','schema','schema-short']){
      await select.selectOption(id)
      states.push({width,id,content:await lab.locator('pre').textContent(),finish:await lab.locator('code').innerText(),checks:await lab.locator('dd').allInnerTexts()})
      if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)) throw Error('overflow at '+width)
    }
  }
  if(errors.length) throw Error(JSON.stringify(errors))
  return {states,routes,errors}
}
