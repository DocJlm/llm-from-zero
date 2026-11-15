async page => {
  const url='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/image-diffusion'
  const states=[],neighbors=[],pages=[],errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  for(const width of [390,1280]){
    await page.setViewportSize({width,height:850})
    await page.goto(url)
    const panel=page.locator('.cifar-chains')
    const select=name=>panel.getByRole('combobox',{name:new RegExp('^'+name)})
    await panel.locator('figure img').first().waitFor()
    if(width===390){
      const link=page.getByRole('link',{name:'原生采样与断点复跑包',exact:true})
      const [download]=await Promise.all([page.waitForEvent('download'),link.click()])
      await download.saveAs(ARTIFACT_DIR+'/cifar-native-sampling.zip')
    }
    await panel.locator('summary').click()
    for(let slot=0;slot<4;slot++){
      await select('初始噪声').selectOption(String(slot))
      neighbors.push({width,slot,rows:await panel.locator('tbody tr').evaluateAll(rows=>rows.map(r=>Array.from(r.cells,c=>c.innerText)))})
      for(let pos=0;pos<7;pos++){
        await select('反向位置').selectOption(String(pos))
        for(const kind of pos===6?['final']:['state','clean']){
          if(pos===6){if(!(await select('查看内容').isDisabled()))throw Error('final control enabled')}
          else await select('查看内容').selectOption(kind)
          const frames=await panel.locator('figure').evaluateAll(async figures=>Promise.all(figures.map(async fig=>{
            const el=fig.querySelector('img')
            await el.decode()
            if(el.naturalWidth!==32||el.naturalHeight!==32)throw Error(el.src)
            const c=document.createElement('canvas');c.width=c.height=32
            const ctx=c.getContext('2d');ctx.drawImage(el,0,0)
            const rgba=ctx.getImageData(0,0,32,32).data,rgb=new Uint8Array(3072)
            for(let i=0;i<1024;i++)rgb.set(rgba.subarray(4*i,4*i+3),3*i)
            const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',rgb))
            return {file:el.src.split('/').pop(),hash:Array.from(digest,v=>v.toString(16).padStart(2,'0')).join(''),caption:fig.querySelector('figcaption span').innerText}
          })))
          states.push({width,slot,pos,kind,frames})
        }
      }
    }
    if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('overflow '+width)
    await page.locator('.pager-link.next').click()
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1613)
    pages.push({width,next:page.url()})
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {states,neighbors,pages,errors}
}
