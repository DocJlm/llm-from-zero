async page=>{
  const {root,width,theme}=__CONFIG__
  const errors=[],steps=[]
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
  await page.setViewportSize({width,height:900})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(root+'/')
  const button=page.getByRole('button',{name:'搜索教程'})
  const panel=page.locator('.VPLocalSearchBox')
  const field=panel.locator('input[type=search]')
  await button.waitFor()
  await page.evaluate(()=>{
    performance.setResourceTimingBufferSize(2000)
    const durations=[]
    const observer=new PerformanceObserver(list=>{
      for(const {startTime,duration} of list.getEntries())durations.push({startTime,duration})
    })
    observer.observe({type:'longtask'})
    window.searchMeasurement={observer,durations}
  })
  const time=()=>page.evaluate(()=>performance.now())
  const pairs=[['十秒为什么','minimax-h3'],['模型卡上的','minimax-music3']]
  for(let cycle=0;cycle<3;cycle++){
    for(let edit=0;edit<2;edit++){
      const [query,slug]=pairs[edit]
      const start=await time()
      if(!edit)await button.click()
      await field.waitFor()
      const visible=await time()
      await field.fill(query)
      const result=panel.locator('a.result').first()
      await result.and(panel.locator('a[href*="/papers/'+slug+'#"]')).waitFor({timeout:60000})
      const hit=await time()
      const target=await result.getAttribute('href')
      await page.waitForTimeout(200)
      const longTasks=await page.evaluate(({start,hit})=>window.searchMeasurement.durations.filter(
        t=>t.startTime>=start&&t.startTime<hit).map(t=>t.duration),{start,hit})
      steps.push({cycle,operation:edit?'change':cycle?'reopen':'first',query,target,
        startMs:Math.round(start),inputVisibleMs:Math.round(visible-start),hitMs:Math.round(hit-start),longTasks})
    }
    await field.press('Escape')
    await panel.waitFor({state:'detached'})
    await page.waitForTimeout(250)
  }
  const metadata=await page.evaluate(()=>{
    window.searchMeasurement.observer.disconnect()
    return {browser:navigator.userAgent,resources:performance.getEntriesByType('resource')
      .filter(r=>r.name.includes('localSearchIndexroot')).map(r=>({
        file:r.name.split('/').pop(),startMs:Math.round(r.startTime),durationMs:Math.round(r.duration),
        transfer:r.transferSize,encoded:r.encodedBodySize,decoded:r.decodedBodySize}))}
  })
  return {width,theme,steps,errors,...metadata}
}
