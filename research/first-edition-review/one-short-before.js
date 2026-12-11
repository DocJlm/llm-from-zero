async page => {
  const {root} = __CONFIG__
  await page.goto(root+'labs/practice-audit#one-short')
  await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
  const box=page.locator('main .vp-doc details').filter({hasText:'核对两次报告'})
  await box.locator('summary').click()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  const cases=[]
  for (const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    cases.push(await box.evaluate((box,width)=>{
      const table=box.querySelector('table')
      const html=document.documentElement
      const states=[]
      for(const font of [16,19,22]){
        html.style.setProperty('--ev-doc-font-size',font+'px')
        const range=document.createRange()
        range.selectNodeContents(table.rows[1].cells[0])
        states.push({font,page:html.scrollWidth,visible:table.clientWidth,needed:table.scrollWidth,
                     number_lines:range.getClientRects().length})
      }
      html.style.removeProperty('--ev-doc-font-size')
      return {width,states}
    },width))
  }
  return {cases}
}
