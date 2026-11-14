async page => {
  const base='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/'
  const windows=[], predictions=[], pages=[], errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  for (const width of [390,1280]) {
    await page.setViewportSize({width,height:850})
    await page.goto(base+'multimodal-instruction-data')
    for(const order of [1606,1607]){
      await page.waitForFunction(n=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===n,order)
      const doc=page.locator('.vp-doc')
      const link=doc.getByRole('link',{name:'图文监督与证据评分实验包'})
      if(await link.count()!==1)throw Error('download link '+order)
      if(width===390 && order===1606){
        const [d]=await Promise.all([page.waitForEvent('download'),link.click()])
        await d.saveAs(ARTIFACT_DIR+'/instruction-evidence.zip')
      }
      for(const fold of await doc.locator('details').all()){
        const summary=fold.locator('summary').first()
        if(await fold.getAttribute('open')!==null)await summary.press('Enter')
        await summary.press('Enter')
        if(await fold.getAttribute('open')===null || (await fold.innerText()).trim()===(await summary.innerText()).trim())throw Error('exercise '+order)
        await summary.press('Enter')
      }
      if(order===1606){
        const panel=doc.locator('.instruction-window')
        for(const mode of ['last_assistant','all_assistant']){
          await panel.getByRole('combobox',{name:/^监督范围/}).selectOption(mode)
          for(let step=1;step<=20;step++){
            await panel.getByRole('combobox',{name:/^更新步数/}).selectOption(String(step))
            const cells=await panel.locator('tbody tr').evaluateAll(rows=>rows.map(r=>Array.from(r.cells,c=>c.textContent)))
            windows.push({width,mode,step,cells,targets:await panel.locator('strong').innerText()})
          }
        }
      }else{
        const panel=doc.locator('.observed-evidence')
        const g=panel.getByRole('combobox',{name:/^问题组/}), c=panel.getByRole('combobox',{name:/^输入条件/})
        const options=loc=>loc.locator('option').evaluateAll(opts=>opts.map(o=>o.value))
        for(const name of await options(g)){
          await g.selectOption(name)
          for(const id of await options(c)){
            await c.selectOption(id)
            const cells=await panel.locator('table').first().locator('tbody tr').evaluateAll(rows=>rows.map(r=>Array.from(r.cells,v=>v.textContent)))
            const pictures=await panel.locator('img').evaluateAll(imgs=>Promise.all(imgs.map(async im=>{
              await im.decode();return [new URL(im.src).pathname,im.naturalWidth,im.naturalHeight]
            })))
            predictions.push({width,id,cells,pictures,choices:await panel.locator('.choice-results').allTextContents()})
            if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('overflow '+id)
          }
        }
      }
      if(await doc.locator('.katex-error').count() || await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('render '+order)
      pages.push({width,order,folds:await doc.locator('details').count(),math:await doc.locator('.katex').count()})
      await page.locator('.pager-link.next').click()
    }
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1608)
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {pages,windows,predictions,errors}
}
