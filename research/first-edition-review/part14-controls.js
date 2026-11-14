async page => {
  const base = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/course/14-evaluation-reliability/'
  const routes = ['designing-task-evaluation','interpreting-perplexity','scoring-text-and-code','comparing-uncertain-scores','checking-model-judges','checking-answer-evidence']
  const states = [], errors = []
  page.on('pageerror', err => errors.push(err.message))
  for (const route of routes) {
    await page.goto(base + route)
    const link = page.locator('.vp-doc').getByRole('link',{name:'第十四编评测实验包'})
    if (await link.count() !== 1 || !(await link.getAttribute('href')).endsWith('/evaluation-reliability/evaluation-reliability.zip')) throw Error(route)
    if (route === routes[0]) {
      const [file] = await Promise.all([page.waitForEvent('download'), link.click()])
      await file.saveAs(ARTIFACT_DIR + '/' + file.suggestedFilename())
    }
  }
  for (const width of [390,1280]) {
    await page.setViewportSize({width,height:850})
    await page.goto(base+'calibrating-confidence')
    const lab=page.locator('.calibration-threshold'), slider=lab.getByRole('slider')
    await slider.press('Home')
    for (let t=0; t<=10; t++) {
      if (t) await slider.press('ArrowRight')
      const actual=await lab.locator('li').allInnerTexts()
      const ids=actual.flatMap((row,i)=>row.endsWith('接受')?[i+1]:[])
      const expected=[1,2,4,4,6,6,8,9].flatMap((p,i)=>p>=t?[i+1]:[])
      const errorsKept=expected.filter(id=>[1,3,5].includes(id)).length
      const msg=await lab.locator('[aria-live]').innerText()
      if (ids.join()!==expected.join() || !msg.includes('覆盖率 '+ids.length+'/8') ||
          !msg.includes(ids.length?'错误比例为 '+errorsKept+'/'+ids.length:'未定义（没有接受项）') ||
          Number(await lab.locator('output').textContent())!==t/10) throw Error(msg)
      states.push({width,t,ids,msg})
    }
    if (await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)) throw Error('overflow')
  }
  if (errors.length) throw Error(JSON.stringify(errors))
  return {routes,states,errors}
}
