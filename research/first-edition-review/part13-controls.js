async page => {
  const base='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/13-inference-deployment/'
  const routes=['request-lifecycle','prefill-and-decode','kv-cache','cache-allocation','serving-schedule','affine-quantization','quantization-methods','speculative-decoding','local-deployment','model-service','benchmark']
  const errors=[], cases=[], downloads=[]
  page.on('pageerror',e=>errors.push(e.message))
  for (const [i,route] of routes.entries()) {
    await page.goto(base+route)
    const link=page.locator('.vp-doc').getByRole('link',{name:'第十三编推理实验包'})
    if(await link.count()!==1 || !(await link.getAttribute('href')).endsWith('/inference-experiments/inference-experiments.zip')) throw Error(route)
    const evidence=page.locator('.vp-doc').getByRole('link',{name:'CPU 原始问答与服务记录'})
    if(i>=8 && (await evidence.count()!==1 || !(await evidence.getAttribute('href')).endsWith('/inference-cpu-record/inference-cpu-record.zip'))) throw Error('model evidence '+route)
    if(!i || i===8){
      const [file]=await Promise.all([page.waitForEvent('download'),(!i?link:evidence).click()])
      downloads.push(file.suggestedFilename()); await file.saveAs(ARTIFACT_DIR+'/'+file.suggestedFilename())
    }
  }
  for(const width of [390,1280]){
    await page.setViewportSize({width,height:850})
    await page.goto(base+routes[4])
    const lab=page.locator('.batch-round'), select=lab.getByRole('combobox'), range=lab.getByRole('slider')
    for(const mode of ['locked','continuous']){
      await select.selectOption(mode); await range.press('Home')
      const max=mode==='locked'?6:4
      for(let round=1; round<=max; round++){
        if(round>1) await range.press('ArrowRight')
        if(Number(await lab.locator('output').textContent())!==round) throw Error('wrong round')
        cases.push({width,mode,round,rows:await lab.locator('.requests div').allInnerTexts()})
      }
    }
    await select.selectOption('locked');await range.press('End');await select.selectOption('continuous')
    if(await range.inputValue()!=='4' || await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)) throw Error('round clamp or overflow')
  }
  if(errors.length) throw Error(JSON.stringify(errors))
  return {routes,downloads,cases,errors}
}
