async page=>{
  const cfg=__CONFIG__,cases=[],errors=[]
  page.on('pageerror',e=>errors.push(e.message.slice(0,120)))
  for(const job of cfg.jobs){
    const {width,height,period,id}=job
    await page.setViewportSize({width,height})
    await page.goto(job.url,{waitUntil:'load'})
    const img=page.locator('img')
    const screen=await img.evaluate(i=>[i.naturalWidth,i.naturalHeight,devicePixelRatio])
    if(screen.join(',')!==[width,height,1].join(','))throw Error('native size expected')
    const shots=[]
    const start=Date.now()
    while(Date.now()-start<period*3+400){
      const before=Date.now()-start
      const name=id+'-'+String(shots.length).padStart(4,'0')+'.png'
      await page.screenshot({path:cfg.out+'/'+name,animations:'allow'})
      shots.push([name,before,Date.now()-start])
      if(period===6000)await page.waitForTimeout(90)
    }
    cases.push({id,screen,elapsed:Date.now()-start,shots})
  }
  return {cases,errors}
}
