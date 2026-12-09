async page=>{
  const {root,widths}=__CONFIG__
  const errors=[],samples=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.emulateMedia({reducedMotion:'reduce',colorScheme:'light'})
  await page.goto(root+'/labs/document-splits')
  const desk=page.locator('main .split-desk')
  const settings=page.getByRole('button',{name:'阅读设置',exact:true})
  await desk.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  for(let size=16;size<=22;size++){
    await settings.click()
    const slider=page.locator('#reading-preferences input').first()
    await slider.press(size===16?'Home':'ArrowRight')
    if(await slider.inputValue()!==String(size))throw Error('font setting')
    await page.keyboard.press('Escape')
    for(const width of widths){
      await page.setViewportSize({width,height:880})
      const state=await desk.evaluate(el=>{
        const buttons=[...el.querySelectorAll('.switches button')]
        const lines=buttons.map(node=>{
          const range=document.createRange()
          range.selectNodeContents(node)
          return new Set([...range.getClientRects()].filter(r=>r.width>0).map(r=>Math.round(r.top))).size
        })
        return {font:parseFloat(getComputedStyle(el).fontSize),inner:el.clientWidth,
          cols:getComputedStyle(el.querySelector('.switches')).gridTemplateColumns.split(' ').length,
          lines,overflow:document.documentElement.scrollWidth>innerWidth||
            [el,...el.querySelectorAll('label,button,div')].some(x=>x.scrollWidth>x.clientWidth+1)}
      })
      if(size!==state.font||state.lines.length!==6||state.lines.includes(0))throw Error(JSON.stringify(state))
      samples.push([width,size,state.inner,state.cols,state.lines.join(''),state.overflow])
    }
  }
  return {samples,errors,browser:await page.evaluate(()=>navigator.userAgent)}
}
