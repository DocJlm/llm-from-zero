async page => {
  const base='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/15-applications/'
  const routes=['agent-control-loop','task-state-and-memory','untrusted-data-and-permissions','delivering-a-debuggable-assistant']
  const errors=[], states=[]
  page.on('pageerror',e=>errors.push(e.message))
  for(const route of routes){
    await page.goto(base+route)
    const link=page.locator('.vp-doc').getByRole('link',{name:'控制循环与学习助手实验包'})
    if(await link.count()!==1 || !(await link.getAttribute('href')).endsWith('/assistant-workbook/assistant-workbook.zip')) throw Error(route)
    if(route===routes[3]){
      const [download]=await Promise.all([page.waitForEvent('download'),link.click()])
      await download.saveAs(ARTIFACT_DIR+'/'+download.suggestedFilename())
    }
  }
  for(const width of [390,1280]){
    await page.setViewportSize({width,height:850})
    await page.goto(base+routes[1])
    const lab=page.locator('.recovery-record')
    for(let i=0;i<4;i++){
      await lab.getByRole('combobox').selectOption(String(i))
      states.push({width,i,events:await lab.locator('ol code').allTextContents(),lines:await lab.locator('p').allTextContents()})
      if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)) throw Error('overflow')
    }
  }
  if(errors.length) throw Error(JSON.stringify(errors))
  return {states,routes,errors}
}
