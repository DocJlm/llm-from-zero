async page=>{
  const url='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/image-diffusion'
  const pages=[],errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  for(const width of [390,1280]){
    await page.setViewportSize({width,height:850});await page.goto(url)
    await page.locator('.cifar-chains figure img').first().waitFor()
    await page.locator('.pager-link.next').click()
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1613)
    const img=page.locator('img[src$="/latent-construction/vq-codes.png"]')
    await img.scrollIntoViewIfNeeded()
    const picture=await img.evaluate(async el=>{
      await el.decode()
      const c=document.createElement('canvas');c.width=el.naturalWidth;c.height=el.naturalHeight
      const ctx=c.getContext('2d');ctx.drawImage(el,0,0)
      const rgba=ctx.getImageData(0,0,c.width,c.height).data,rgb=new Uint8Array(c.width*c.height*3)
      for(let i=0;i<c.width*c.height;i++)rgb.set(rgba.subarray(4*i,4*i+3),3*i)
      const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',rgb)),v=>v.toString(16).padStart(2,'0')).join('')
      return {width:c.width,height:c.height,displayed:el.getBoundingClientRect().width,hash}
    })
    const link=page.getByRole('link',{name:'算术报告与五个网络的读者实验包',exact:true})
    if(await link.count()!==1)throw Error('reader link')
    if(width===390){
      const [download]=await Promise.all([page.waitForEvent('download'),link.click()])
      await download.saveAs(ARTIFACT_DIR+'/latent-construction.zip')
    }
    if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('overflow')
    await page.locator('.pager-link.next').click()
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1614)
    pages.push({width,picture,next:page.url()})
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {pages,errors}
}
