async page => {
  const base='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/'
  const signal=[],readings=[],pages=[],errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  const options=loc=>loc.locator('option').evaluateAll(opts=>opts.map(o=>o.value))
  const media=loc=>loc.evaluateAll(async elements=>{
    const checked=[]
    for(const el of elements){
    el.muted=true
    if(el.readyState<1){
      const ready=new Promise((resolve,reject)=>{el.addEventListener('loadedmetadata',resolve,{once:true});el.addEventListener('error',()=>reject(Error(el.currentSrc)),{once:true})})
      el.preload='metadata';el.load()
      await Promise.race([ready,new Promise((_,reject)=>setTimeout(()=>reject(Error('audio metadata timeout')),12000))])
    }
    await el.play();el.pause()
      checked.push({path:new URL(el.currentSrc).pathname,seconds:el.duration})
    }
    return checked
  })
  for(const width of [390,1280]){
    await page.setViewportSize({width,height:850});await page.goto(base+'audio-inputs')
    for(const order of [1608,1609]){
      await page.waitForFunction(n=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===n,order)
      const doc=page.locator('.vp-doc'),link=doc.getByRole('link',{name:'声音输入与转写实验包'})
      if(await link.count()!==1)throw Error('download link '+order)
      if(width===390 && order===1608){
        const [d]=await Promise.all([page.waitForEvent('download'),link.click()])
        await d.saveAs(ARTIFACT_DIR+'/speech-clock.zip')
      }
      for(const fold of await doc.locator('details').all()){
        const summary=fold.locator('summary').first()
        if(await fold.getAttribute('open')!==null)await summary.press('Enter')
        await summary.press('Enter')
        if(await fold.getAttribute('open')===null || (await fold.innerText()).trim()===(await summary.innerText()).trim())throw Error('exercise '+order)
        await summary.press('Enter')
      }
      if(order===1608){
        const panel=doc.locator('.audio-pair'),select=panel.getByRole('combobox',{name:/^两段声音/})
        for(const key of await options(select)){
          await select.selectOption(key)
          const cells=await panel.locator('tbody tr').evaluateAll(rows=>rows.map(r=>Array.from(r.cells,c=>c.textContent)))
          signal.push({width,key,cells,audio:await media(panel.locator('audio'))})
        }
      }else{
        const panel=doc.locator('.speech-reading'),s=panel.getByRole('combobox',{name:/^朗读片段/}),c=panel.getByRole('combobox',{name:/^声音条件/})
        for(const id of await options(s)){
          await s.selectOption(id)
          for(const kind of await options(c)){
            await c.selectOption(kind)
            const cells=await panel.locator('tbody tr').evaluateAll(rows=>rows.map(r=>Array.from(r.cells,v=>v.textContent)))
            const slider=panel.getByRole('slider')
            await slider.press('Home')
            const first=await panel.locator('.frame-value').innerText()
            await slider.press('End')
            const last=await panel.locator('.frame-value').innerText()
            readings.push({width,id,kind,cells,first,last,audio:await media(panel.locator('audio'))})
            if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('overflow '+id)
          }
        }
      }
      if(await doc.locator('.katex-error').count() || await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('render '+order)
      pages.push({width,order,folds:await doc.locator('details').count(),math:await doc.locator('.katex').count()})
      await page.locator('.pager-link.next').click()
    }
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1610)
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {signal,readings,pages,errors}
}
