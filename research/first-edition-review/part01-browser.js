async page => {
  const base = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/course/'
  const first = base+'01-understanding-models/'
  const slugs = ['model-parameters-training','text-and-next-token','from-base-to-assistant','prompt-retrieval-finetuning','model-and-product','model-size-and-openness','evidence-and-evaluation','choose-learning-route']
  const errors=[]
  page.on('pageerror', e=>errors.push(e.message))
  const diagrams=[], lessons=[], runs=[], tokens=[], requests=[]
  const ready=()=>page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  await page.setViewportSize({width:390,height:844})
  for (const slug of slugs) {
    const response=await page.goto(first+slug)
    await ready()
    if (response.status()!==200) throw Error(slug)
    const body=page.locator('.vp-doc')
    const details=await body.locator('details').all()
    for (const item of details) {
      const summary=item.locator('summary').first()
      if (await item.getAttribute('open')!==null) await summary.press('Enter')
      await summary.press('Enter')
      if (await item.getAttribute('open')===null || (await item.innerText()).trim()===(await summary.innerText()).trim()) throw Error(slug+' disclosure')
      await summary.press('Enter')
    }
    for (const img of await body.locator('img').all()) {
      const dimension=await img.evaluate(async n=>{await n.decode();return {path:n.getAttribute('src'),width:n.naturalWidth,height:n.naturalHeight}})
      if (!dimension.width) throw Error(slug+' image')
      diagrams.push({slug,...dimension})
    }
    lessons.push({slug,title:await body.locator('h1').innerText(),sections:await body.locator('h2').count(),disclosures:details.length})
    if (slug==='model-parameters-training') {
      if (!(await body.textContent()).includes('带符号偏差的乘数')) throw Error('missing corrected text')
      const lab=body.locator('.parameter-lab')
      const read=()=>lab.locator('.metrics strong').allInnerTexts()
      for (const rate of [0.05,0.1,0.2,0.39,0.4,0.5]) {
        await lab.getByLabel('学习率（换值会重开）').selectOption(String(rate))
        for (let step=1; step<=4; step++) {
          await lab.getByRole('button',{name:'训练一步',exact:true}).press('Enter')
          const state=(await read()).map(s=>Number(s.replaceAll(',','')))
          const d=-2*Math.pow(1-5*rate,step)
          if (state[0]!==step || Math.abs(state[1]-(2+d))>1e-7 || Math.abs(state[2]-2.5*d*d)>1e-7) throw Error(JSON.stringify({rate,step,state}))
        }
        const before=await read()
        await lab.getByLabel('输入盒数').fill('5')
        const predicted=Number((await lab.locator('output strong').innerText()).replaceAll(',',''))
        if (Math.abs(predicted-5*Number(before[1].replaceAll(',','')))>1e-7 || JSON.stringify(before)!==JSON.stringify(await read())) throw Error('inference')
        runs.push({rate,steps:4,weight:before[1],loss:before[2],prediction:predicted})
      }
    }
    if (slug==='text-and-next-token') {
      const root=body.locator('.token-explorer')
      await root.getByRole('radio',{name:'真实分词样例'}).check()
      const select=root.locator('#token-sample')
      for (let i=0;i<await select.locator('option').count();i++) {
        await select.selectOption(String(i))
        tokens.push((await root.locator('.token-pieces small').allInnerTexts()).map(x=>Number(x.match(/\d+/)[0])))
      }
    }
    if (slug==='model-and-product') {
      const demo=body.locator('.request-walkthrough')
      for (const scenario of ['current','old','denied','missing']) {
        await demo.locator('select').selectOption(scenario)
        const trace=[]
        for (const step of await demo.locator('.steps button').all()) {
          await step.press('Enter')
          trace.push(await demo.locator('.trace').innerText())
        }
        requests.push({scenario,trace})
      }
    }
  }
  const next=page.locator('.vp-doc a').filter({hasText:'文件、路径与终端'}).last()
  await next.click()
  await ready()
  if (!page.url().endsWith('/02-computer-python/files-paths-terminal') || errors.length) throw Error(JSON.stringify({url:page.url(),errors}))
  return {lessons,diagrams,runs,tokens,requests,next:page.url(),errors}
}
