async (page) => {
  const report={passed:false,scope:'only shortened reduction option label and affected layout; no repeated model or full widget tests',widths:[]}
  try{
    const root=page.locator('[data-unified-mode="reduction"]'),select=root.getByRole('combobox',{name:'怎样归约',exact:true})
    await select.selectOption('naive')
    if(await select.locator('option:checked').innerText()!=='错误：两组均值等权')throw new Error('updated label not loaded')
    for(const width of [1440,390,320]){
      await page.setViewportSize({width,height:900})
      const check=await select.evaluate(e=>{
        const s=getComputedStyle(e),c=document.createElement('canvas').getContext('2d')
        c.font=s.fontWeight+' '+s.fontSize+' '+s.fontFamily
        const available=e.clientWidth-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight)
        return {available,options:Array.from(e.options).map(o=>({text:o.text,text_width:c.measureText(o.text).width}))}
      })
      if(check.options.some(o=>o.text_width>check.available))throw new Error('option clipped at '+width)
      report.widths.push({width,...check})
    }
    await page.setViewportSize({width:1440,height:1000})
    const size=await root.boundingBox();await page.setViewportSize({width:1440,height:Math.ceil(size.height)+200})
    await root.evaluate(e=>window.scrollTo(0,window.scrollY+e.getBoundingClientRect().top-120))
    report.screenshot='output/playwright/unified1617/final-desktop-light-reduction.png'
    await root.screenshot({path:report.screenshot})
    await page.setViewportSize({width:1440,height:1000})
    report.passed=true
  }catch(error){report.error=String(error.stack)}
  return report
}
