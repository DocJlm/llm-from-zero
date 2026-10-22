async page => {
 await page.setViewportSize({width:1600,height:1100})
 const flash=page.url().endsWith('glm-5.3-flash'),indices=flash?[5,6,7,8,9,10,11,12]:[5,6,7],name=flash?'glm-5.3-flash':'glm-5.3',shots=[]
 for(const n of indices){
  const el=page.locator('img').nth(n)
  await el.scrollIntoViewIfNeeded()
  await el.evaluate(e=>e.decode())
  const path='.references/glm53-primary-v1/blogs/'+name+'-image-'+n+'.png'
  await el.screenshot({path})
  shots.push({index:n,path,src:await el.getAttribute('src'),bounds:await el.boundingBox()})
 }
 return {url:page.url(),shots,other_media:await page.locator('video,iframe,canvas').evaluateAll(es=>es.map(e=>({tag:e.tagName,src:e.getAttribute('src'),title:e.getAttribute('title')})))}
}
