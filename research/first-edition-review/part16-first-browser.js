async page => {
  const url='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/latent-image-generation'
  const results=[],downloads=[],errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  for (const width of [390,1280]) {
    await page.setViewportSize({width,height:850});await page.goto(url)
    const panel=page.locator('.first-reconstruction')
    const select=name=>panel.getByRole('combobox',{name:new RegExp('^'+name)})
    await panel.locator('canvas').first().waitFor()
    if(width===390) {
      const [item]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'重建结果、潜缓存与复跑实验包',exact:true}).click()])
      await item.saveAs(ARTIFACT_DIR+'/first-stage-reconstruction.zip')
      downloads.push(item.suggestedFilename())
    }
    await panel.locator('summary').click()
    for(const split of ['train','dev','combination_holdout']){
      await select('数据划分').selectOption(split)
      const slider=panel.getByRole('slider',{name:'图像行号'})
      for(const row of [0, Math.floor(+await slider.getAttribute('max')/2), +await slider.getAttribute('max')]){
        if(row===0)await slider.press('Home')
        else if(row===+await slider.getAttribute('max'))await slider.press('End')
        else await slider.evaluate((el,n)=>{el.value=String(n);el.dispatchEvent(new Event('input',{bubbles:true}))},row)
        for(const variant of ['mode','draw0','draw1','draw2','draw3']){
          await select('KL 解码输入').selectOption(variant)
          const key=split+'-'+row+'-'+variant
          await panel.locator('[data-rendered="'+key+'"]').waitFor()
          const cards=await panel.locator('figure').evaluateAll(async fs=>Promise.all(fs.map(async fig=>{
            const pix=fig.querySelector('canvas').getContext('2d').getImageData(0,0,32,32).data
            const rgb=new Uint8Array(3072)
            for(let i=0;i<1024;i++){if(pix[4*i+3]!==255)throw Error('alpha');rgb.set(pix.subarray(4*i,4*i+3),3*i)}
            const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',rgb)),b=>b.toString(16).padStart(2,'0')).join('')
            return {sha,lines:Array.from(fig.querySelectorAll('p'),el=>el.innerText)}
          })))
          const cells=await panel.locator('tbody tr').evaluateAll(tr=>tr.map(r=>Array.from(r.cells,c=>c.innerText)))
          results.push({width,split,row,variant,cards,cells})
        }
      }
    }
    if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('overflow')
    await page.locator('.pager-link.next').click()
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1614)
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {results,downloads,errors}
}
