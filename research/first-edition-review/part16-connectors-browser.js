async page => {
  const root = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/'
  const pages = [], states = [], errors = []
  page.on('pageerror', e => errors.push(e.message))
  for (const width of [390,1280]) {
    await page.setViewportSize({width,height:850})
    await page.goto(root+'visual-language-connectors')
    for (const order of [1604,1605]) {
      await page.waitForFunction(n=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===n,order)
      const doc=page.locator('.vp-doc')
      const archive=doc.getByRole('link',{name:'视觉连接器与分辨率实验包'})
      if(await archive.count()!==1)throw Error('download link '+order)
      if(order===1604 && width===390){
        const [download]=await Promise.all([page.waitForEvent('download'),archive.click()])
        await download.saveAs(ARTIFACT_DIR+'/vision-language.zip')
      }
      for(const fold of await doc.locator('details').all()){
        const summary=fold.locator('summary').first()
        if(await fold.getAttribute('open')!==null)await summary.press('Enter')
        await summary.press('Enter')
        if(await fold.getAttribute('open')===null || (await fold.innerText()).trim()===(await summary.innerText()).trim())throw Error('exercise '+order)
        await summary.press('Enter')
      }
      if(order===1605){
        const panel=doc.locator('.budget-observations')
        const select=panel.getByRole('combobox',{name:/^选择请求/})
        const ids=await select.locator('option').evaluateAll(opts=>opts.map(o=>o.value))
        if(ids.length!==16)throw Error('request options')
        for(const id of ids){
          await select.selectOption(id)
          const cells=await panel.locator('tbody tr').evaluateAll(rows=>rows.map(r=>Array.from(r.cells,c=>c.textContent)))
          const pictures=[]
          for(const i of [0,1,2]){
            await panel.getByRole('combobox',{name:/^查看输入像素/}).selectOption(String(i))
            pictures.push(await panel.locator('img').evaluateAll(imgs=>Promise.all(imgs.map(async im=>{
              await im.decode()
              return {path:new URL(im.src).pathname,width:im.naturalWidth,height:im.naturalHeight}
            }))))
            if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('overflow '+id)
          }
          states.push({width,id,cells,pictures})
        }
      }
      if(await doc.locator('.katex-error').count() || await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('layout '+order)
      pages.push({width,order,folds:await doc.locator('details').count(),formulas:await doc.locator('.katex').count()})
      await page.locator('.pager-link.next').click()
    }
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1606)
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {pages,states,errors}
}
