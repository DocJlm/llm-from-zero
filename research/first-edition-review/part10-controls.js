async page => {
  const base = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/course/10-finetuning/'
  const routes = ['choosing-adaptation','chat-templates-and-labels','small-sft-training','lora-low-rank-updates','qlora-quantized-base','preferences-and-reward-models','direct-preference-optimization','learning-from-a-teacher','combining-adapted-models','checking-retained-abilities']
  const errors = []
  page.on('pageerror', error => errors.push(error.message))
  for (const route of routes) {
    await page.goto(base + route)
    const link = page.locator('.vp-doc').getByRole('link', {name:'第十编 CPU 实验包'})
    if (await link.count() !== 1 || !(await link.getAttribute('href')).endsWith('/finetuning-experiments/finetuning-experiments.zip')) throw Error(route)
    if (route === routes[0]) {
      const [download] = await Promise.all([page.waitForEvent('download'),link.click()])
      if (download.suggestedFilename() !== 'finetuning-experiments.zip') throw Error('Wrong filename')
      await download.saveAs(ARTIFACT_DIR + '/finetuning-experiments.zip')
    }
  }
  const states = []
  for (const width of [390,1280]) {
    await page.setViewportSize({width,height:850})
    await page.goto(base + routes[1])
    const lab = page.locator('.chat-labels')
    const slider = lab.getByRole('slider')
    const box = lab.getByRole('checkbox')
    await slider.waitFor()
    for (const byId of [false,true]) {
      await box.setChecked(byId)
      await slider.press('Home')
      for (let length=1; length<=13; length++) {
        if (length>1) await slider.press('ArrowRight')
        await page.waitForFunction(n=>Number(document.querySelector('.chat-labels output').textContent)===n,length)
        const tokens = await lab.locator('li').allInnerTexts()
        const ids = [2,3,6,5,4,7,5,3,8,5,4,9,5]
        const words = ['BOS','USER','甲','EOT','ASSISTANT','乙','EOT','USER','丙','EOT','ASSISTANT','丁','EOT']
        const positions = []
        for (let i=0; i<13; ++i) {
          const id = i<length ? ids[i] : 5
          const scored = i<length && [5,6,11,12].includes(i) && !(byId && id===5)
          if (scored) positions.push(i)
          const expected = ['位置 '+i, i<length ? words[i] : 'PAD', '编号 '+id, '标签 '+(scored?id:-100)]
          if (scored) expected.push('由位置 '+(i-1)+' 预测')
          if (tokens[i] !== expected.join('\n')) throw Error(JSON.stringify({width,length,i,tokens,expected}))
        }
        const status = await lab.getByRole('status').last().innerText()
        const expected = '有效目标 '+positions.length+' 个，回答结束符 '+positions.filter(i=>ids[i]===5).length+' 个。'+(positions.length?'':'没有可用于平均损失的目标。')
        if (status!==expected || await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)) throw Error(status)
        states.push({width,byId,length,positions})
      }
    }
  }
  if (errors.length) throw Error(JSON.stringify(errors))
  return {routes,states,errors}
}
