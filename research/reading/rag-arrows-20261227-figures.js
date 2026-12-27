async page => {
  const {base,folder}=__CONFIG__
  const views={},outside=[]
  await page.route('**/*',async route=>{
    const url=route.request().url()
    if(url.startsWith(base+'/')||url.startsWith('data:')) await route.continue()
    else { outside.push(url.split(':')[0]);await route.abort() }
  })
  for(const [id,width,height] of [[2104,1319,742],[2106,591,363],[2159,1840,1380],[2163,2021,1368]]){
    await page.setViewportSize({width,height})
    const res=await page.goto(base+'/'+id)
    if(res.status()!==200)throw Error(String(id))
    await page.waitForTimeout(650)
    views[id]=await page.evaluate(()=>{
      const root=document.documentElement
      const boxes=Array.from(document.querySelectorAll('foreignObject'))
      const captions=Array.from(document.querySelectorAll('text'))
      const img=document.querySelector('img')
      const hidden=boxes.filter(b=>{
        const r=b.getBoundingClientRect()
        return !r.width||!r.height||getComputedStyle(b).visibility==='hidden'
      })
      return {kind:root.nodeName,labels:boxes.map(b=>b.textContent.trim().length),
        captions:captions.length,hidden:hidden.length,bitmap:img?[img.naturalWidth,img.naturalHeight]:null}
    })
    await page.screenshot({path:folder+'/rag-'+id+'.png',animations:'disabled',timeout:48000})
  }
  return {views,outside}
}
