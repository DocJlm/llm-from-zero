async page => {
  const {runs,work}=__CONFIG__
  const root='http://127.0.0.1:4270/llm-from-zero/zh-cn/'
  const lab='labs/microbatch-reduction', paper='papers/ultrascale-pipeline'
  const course='course/12-training-systems/pipeline-parallel-training'
  const main=page.locator('main .vp-doc')
  const trace=page.getByRole('region',{name:'微批动作与损失读数'})
  const errors=[], checks=[]
  const require=(v,reason)=>{if(!v)throw Error(reason)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  async function find(q,route){
    await page.goto(root)
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(q)
    await box.locator('a.result').filter({hasText:q}).first().click()
    await page.waitForURL(root+route)
    await main.locator('#'+route.split('#')[1]).waitFor()
  }
  async function layout(width){
    for(const size of [16,19,22]){
      const actual=await page.evaluate(s=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',s+'px')
        return [document.documentElement.scrollWidth,getComputedStyle(document.querySelector('main .vp-doc p')).fontSize]
      },size)
      require(actual[0]===width && actual[1]===size+'px','reader width '+actual)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  }
  async function download(name){
    const link=main.locator('a[href$="/'+name+'"]').first()
    const [file]=await Promise.all([page.waitForEvent('download'),link.click()])
    require(file.suggestedFilename()===name && !await file.failure(),'download '+name)
    await file.saveAs(work+'/'+name)
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await find('九格空等',paper+'#bubble-denominators')
    await layout(width)
    await main.getByRole('link',{name:'两进程微批实验'}).click()
    await page.waitForURL(root+lab+'#pick-the-denominator')
    await trace.waitFor()
    await layout(width)
    let states=0
    const slider=trace.getByRole('slider',{name:'本地动作数'})
    for(const run of runs){
      await trace.getByLabel('排程').selectOption(run.schedule)
      await trace.getByLabel('各微批有效目标数').selectOption(run.mask)
      await trace.getByLabel('反传目标').selectOption(run.objective)
      const expected=[run.logged_mean,run.backprop_objective,run.stages[0].gradient[0][0]].map(n=>n.toFixed(6))
      require(JSON.stringify(await trace.locator('dd').allInnerTexts())===JSON.stringify(expected),'numeric result')
      await slider.focus()
      await slider.press('Home')
      for(let step=0;step<=8;step++){
        if(step)await slider.press('ArrowRight')
        const got=await trace.evaluate(el=>({
          step:Number(el.querySelector('input').value),
          stages:[...el.querySelectorAll('.stage')].map(stage=>({
            done:[...stage.querySelectorAll('li.done')].map(n=>n.textContent),
            current:stage.querySelector('li.current')?.textContent??null,
            queue:stage.querySelector('span').textContent
          }))
        }))
        require(got.step===step,'slider')
        run.stages.forEach((stage,i)=>{
          const events=stage.events.slice(0,step)
          const forward=events.filter(e=>e[0]==='F').map(e=>e.slice(1))
          const pending=forward.filter(n=>!events.includes('B'+n))
          require(JSON.stringify(got.stages[i].done)===JSON.stringify(events),'trace')
          require(got.stages[i].current===(events.at(-1)??null),'current event')
          require(got.stages[i].queue==='待回传微批：'+(pending.join('、')||'无')+'。全程峰值 '+stage.peak+' 份。','in flight')
        })
        states++
      }
    }
    await slider.press('Home')
    for(let i=0;i<4;i++)await slider.press('ArrowRight')
    const box=await trace.boundingBox()
    await page.setViewportSize({width,height:Math.max(900,Math.ceil(box.height)+220)})
    await trace.evaluate(el=>window.scrollBy(0,el.getBoundingClientRect().top-150))
    const label=trace.locator('label').first()
    require(await label.evaluate(el=>{
      const r=el.getBoundingClientRect()
      return el.contains(document.elementFromPoint(r.left+5,r.top+5))
    }),'first control obscured')
    await trace.screenshot({path:work+'/trace-'+width+'.png'})
    await page.setViewportSize({width,height:900})
    if(width===390)await download('microbatch-reduction.zip')
    await find('零个有效位置为什么还要回消息',lab+'#empty-microbatch')
    await main.getByRole('link',{name:'第十二编 Lab75'}).click()
    await page.waitForURL(root+course)
    await main.getByRole('link',{name:'Ultra-Scale Playbook 流水线带读'}).waitFor()
    if(width===390)await download('training-systems.zip')
    await main.getByRole('link',{name:'Ultra-Scale Playbook 流水线带读'}).click()
    await page.waitForURL(root+paper+'#logged-and-backward')
    checks.push({width,states})
  }
  require(!errors.length,JSON.stringify(errors))
  return {checks,errors}
}
