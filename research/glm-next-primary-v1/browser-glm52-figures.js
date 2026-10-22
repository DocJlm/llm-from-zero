async page => {
 if(page.url()!=='https://z.ai/blog/glm-5.2')throw new Error('wrong source')
 await page.setViewportSize({width:1365,height:1000});const rows=[]
 for(const i of [6,7,8,9,10,11]){
  const el=page.locator('img').nth(i);await el.scrollIntoViewIfNeeded();await el.evaluate(img=>img.decode())
  const file='.references/glm-next-primary-v1/blogs/glm-5.2-image-'+String(i).padStart(2,'0')+'.png'
  await el.screenshot({path:file});rows.push({index:i,path:file,...await el.evaluate(img=>({src:img.currentSrc,alt:img.alt,naturalWidth:img.naturalWidth,naturalHeight:img.naturalHeight}))})
 }
 return {status:'captured_not_yet_viewed',images:rows}
}
