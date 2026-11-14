async page => {
  const base = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/course/11-reinforcement/'
  const routes = ['learning-from-scores','policy-gradients-from-expectations','baselines-values-advantages','controlling-policy-changes','ppo-clipping','group-relative-objectives','answer-verifiers','small-reward-training','reasoning-model-pipeline','test-time-compute','rl-resource-costs','evaluating-reasoning-training']
  const errors = [], diagrams = [], cases = []
  page.on('pageerror', e=>errors.push(e.message))
  for (const [i,route] of routes.entries()) {
    await page.goto(base+route)
    const link=page.locator('.vp-doc').getByRole('link',{name:'第十一编 CPU 实验包'})
    if (await link.count() !== 1 || !(await link.getAttribute('href')).endsWith('/reinforcement-experiments/reinforcement-experiments.zip')) throw Error(route)
    if (!i) {
      const [download]=await Promise.all([page.waitForEvent('download'),link.click()])
      if (download.suggestedFilename()!=='reinforcement-experiments.zip') throw Error('download')
      await download.saveAs(ARTIFACT_DIR+'/reinforcement-experiments.zip')
    }
  }
  for (const width of [390,1280]) {
    await page.setViewportSize({width,height:850})
    for (const [route,count] of [[routes[8],2],[routes[9],2],[routes[10],1]]) {
      await page.goto(base+route)
      await page.waitForFunction(n=>document.querySelectorAll('.teaching-diagram .diagram-scroll svg').length===n,count)
      const boxes=await page.locator('.teaching-diagram .diagram-scroll svg').evaluateAll(nodes=>nodes.map(n=>({width:n.viewBox.baseVal.width,height:n.viewBox.baseVal.height})))
      if (boxes.some(b=>b.width<=0 || b.height<=0)) throw Error(route)
      diagrams.push({width,route,boxes})
    }
    await page.goto(base+routes[4])
    const lab=page.locator('.ppo-lab'), range=lab.getByRole('slider'), select=lab.getByRole('combobox')
    for (const advantage of [2,-2]) {
      await select.selectOption(String(advantage))
      await range.press('Home')
      let checked=0; const samples=[]
      for (let h=50;h<=150;h++) {
        if (h>50) await range.press('ArrowRight')
        const state=await lab.evaluate(el=>({
          ratio:el.querySelector('output').textContent,
          values:Array.from(el.querySelectorAll('dd'),n=>Number(n.textContent)),
          slope:el.querySelector('.slope').textContent,
          point:[...['cx','cy']].map(k=>Number(el.querySelector('circle').getAttribute(k)))
        }))
        const r=h/100, raw=r*advantage, bounded=Math.max(.8,Math.min(1.2,r))*advantage
        const score=advantage>0 ? Math.min(r,1.2)*advantage : Math.max(r,.8)*advantage
        const left=advantage>0 ? (h<=120?2:0) : (h<=80?0:-2)
        const right=advantage>0 ? (h<120?2:0) : (h<80?0:-2)
        if (Number(state.ratio)!==r || state.values.some((v,i)=>Math.abs(v-[raw,bounded,score][i])>1e-9)
            || !state.slope.startsWith('左侧斜率 '+left+'，右侧斜率 '+right+'。')
            || Math.abs(state.point[0]-(38+(r-.5)*250))>1e-8 || Math.abs(state.point[1]-(14+(3-score)*25))>1e-8) throw Error(JSON.stringify({h,advantage,state}))
        if ([50,80,100,120,150].includes(h)) samples.push(state)
        checked++
      }
      cases.push({width,advantage,checked,samples})
    }
    if (await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)) throw Error('overflow')
  }
  if (errors.length) throw Error(JSON.stringify(errors))
  return {routes,cases,diagrams,errors}
}
