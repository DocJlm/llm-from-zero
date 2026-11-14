async page => {
  const base='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/'
  const routes=['image-inputs','visual-sequences','image-text-alignment']
  const states=[],pages=[],errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  for (const width of [390,1280]) {
    await page.setViewportSize({width,height:850})
    await page.goto(base+routes[0])
    for (const [i,route] of routes.entries()) {
      if(!(new URL(page.url())).pathname.endsWith('/'+route)) throw Error(route)
      await page.waitForFunction(order=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===order,1601+i)
      const doc=page.locator('.vp-doc')
      const link=doc.getByRole('link',{name:'图像与图文对齐实验包'})
      if(await link.count()!==1) throw Error('missing download '+route)
      if(!i && width===390){
        const [d]=await Promise.all([page.waitForEvent('download'),link.click()])
        await d.saveAs(ARTIFACT_DIR+'/'+d.suggestedFilename())
      }
      const folds=await doc.locator('details').all()
      for(const el of folds){
        const summary=el.locator('summary').first()
        if(await el.getAttribute('open')!==null)await summary.press('Enter')
        await summary.press('Enter')
        if(await el.getAttribute('open')===null || (await el.innerText()).trim()===(await summary.innerText()).trim()) throw Error('empty fold '+route+' '+await summary.innerText())
        await summary.press('Enter')
      }
      if(i===2) {
        const panel=doc.locator('.vision-pairs')
        for(const model of ['clip','siglip']){
          await panel.getByRole('combobox',{name:/^模型/}).selectOption(model)
          for(let index=0;index<12;index++){
            await panel.getByRole('combobox',{name:/^原创图/}).selectOption(String(index))
            const cells=await panel.locator('tbody tr').evaluateAll(rows=>rows.map(r=>Array.from(r.cells,c=>c.textContent)))
            const pictures=await panel.locator('img').evaluateAll(async imgs=>Promise.all(imgs.map(async img=>{
              await img.decode();return {path:new URL(img.src).pathname,width:img.naturalWidth,height:img.naturalHeight}
            })))
            states.push({width,model,index,cells,pictures})
            if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('overflow')
          }
        }
      }
      if(await doc.locator('.katex-error').count() || await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)) throw Error('render '+route)
      for(const img of await doc.locator('img').all()){await img.scrollIntoViewIfNeeded();await img.evaluate(im=>im.decode())}
      pages.push({width,route,details:folds.length,formulas:await doc.locator('.katex').count()})
      const next=page.locator('.pager-link.next')
      const destination=new URL(await next.getAttribute('href'),page.url()).pathname
      await next.click();await page.waitForURL(u=>u.pathname===destination)
    }
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1604)
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {states,pages,errors}
}
