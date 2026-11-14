async page => {
  const base = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/course/12-training-systems/'
  const routes = ['training-step-execution','training-memory-lifecycle','compute-and-bandwidth','training-profiling','training-precision','activation-recompute','kernel-tiles','flash-attention','distributed-collectives','data-parallel-training','sharded-training-state','tensor-sequence-context-parallel','pipeline-parallel-training','expert-parallel-training','training-plan-and-recovery']
  const errors = [], states = []
  page.on('pageerror', e=>errors.push(e.message))
  for (const [i,route] of routes.entries()) {
    await page.goto(base+route)
    const link = page.locator('.vp-doc').getByRole('link',{name:'第十二编训练系统实验包'})
    if (await link.count()!==1 || !(await link.getAttribute('href')).endsWith('/training-systems/training-systems.zip')) throw Error(route)
    if (!i) {
      const [download] = await Promise.all([page.waitForEvent('download'),link.click()])
      if (download.suggestedFilename()!=='training-systems.zip') throw Error('download name')
      await download.saveAs(ARTIFACT_DIR+'/training-systems.zip')
    }
  }
  for (const width of [390,1280]) {
    await page.setViewportSize({width,height:850})
    await page.goto(base+routes[1])
    const lab = page.locator('.storage-lab')
    const select = lab.getByRole('combobox')
    for (let i=0; i<11; i++) {
      await select.selectOption(String(i))
      states.push({width,i,choice:await select.locator('option:checked').innerText(),
        categories:await lab.locator('dl div').allInnerTexts(),entries:await lab.locator('strong').innerText(),
        union:await lab.getByRole('status').innerText()})
      if (await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)) throw Error('overflow')
    }
  }
  if (errors.length) throw Error(JSON.stringify(errors))
  return {routes,states,errors}
}
