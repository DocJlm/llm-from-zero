async page => {
  const {base,work,figures}=__CONFIG__
  const result=[],errors=[]
  page.on('pageerror',e=>errors.push(String(e).slice(0,120)))
  await page.route('**/*',r=>r.request().url().startsWith(base+'/')?r.continue():r.abort())
  for(const {id,width,height} of figures) {
    await page.setViewportSize({width,height})
    for(const mode of ['native','img']) {
      const response=await page.goto(base+'/'+id+'/'+mode,{waitUntil:'load'})
      if(!response.ok())throw Error('render failed')
      await page.evaluate(()=>document.fonts.ready)
      if(mode==='img')await page.locator('img').evaluate(el=>el.decode())
      const info=await page.evaluate(()=>{
        const rect=node=>{
          const r=node.getBoundingClientRect()
          return [r.left,r.top,r.width,r.height].map(i=>Math.round(i*100)/100)
        }
        const root=document.querySelector('svg,img')
        const labels=[...document.querySelectorAll('foreignObject')].map(f=>{
          const range=document.createRange()
          range.selectNodeContents(f)
          const r=rect(range)
          return {bounds:r,text:f.textContent.replace(/\s+/g,' ').trim()}
        })
        return {bounds:rect(root),labels,images:document.querySelectorAll('image').length,
          animations:document.getAnimations().length,viewport:[innerWidth,innerHeight]}
      })
      const snapshots=[]
      for(const t of [0,1]){
        if(t===1)await page.waitForTimeout(610)
        const file=id+'-'+mode+'-'+t+'.png'
        await page.screenshot({path:work+'/'+file})
        snapshots.push(file)
      }
      result.push({id,mode,...info,snapshots})
    }
  }
  return {result,errors,version:page.context().browser().version()}
}
