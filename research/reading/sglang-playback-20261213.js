async page => {
  const {base,dir,clips}=__CONFIG__
  await page.emulateMedia({reducedMotion:'no-preference'})
  const errors=[],runs=[]
  page.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
  page.on('pageerror',e=>errors.push(e.message.slice(0,80)))
  for(const clip of clips){
    await page.setViewportSize({width:clip.width,height:clip.height})
    const res=await page.goto(base+clip.name,{waitUntil:'load'})
    if(!res.ok()) throw Error(clip.name)
    await page.waitForFunction(()=>document.images[0].complete&&document.images[0].naturalWidth===innerWidth)
    const sample=[]
    const begin=Date.now()
    // Record a normally playing animated image, without advancing or seeking its timeline.
    while(Date.now()-begin<clip.period*clip.rounds+800){
      const file=clip.name+'-'+String(sample.length).padStart(4,'0')+'.png'
      const start=Date.now()-begin
      await page.screenshot({path:dir+'/'+file,animations:'allow',scale:'css',timeout:12000})
      sample.push([file,start,Date.now()-begin])
      if(clip.period===6000) await page.waitForTimeout(155)
    }
    runs.push({name:clip.name,sample})
  }
  return {runs,errors}
}
