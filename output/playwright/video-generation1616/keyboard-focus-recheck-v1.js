async (page) => {
  const report={passed:false,scope:'recheck the failed programmatic-focus assertion with real keyboard modality; no component changes'}
  try{
    await page.setViewportSize({width:1440,height:1000})
    const section=page.locator('[data-video-generation-mode="joint"]')
    const slider=section.getByRole('slider',{name:/偏移\+1的概率/})
    await slider.focus()
    report.before=await slider.evaluate(e=>({active:document.activeElement===e,focusVisible:e.matches(':focus-visible'),outlineStyle:getComputedStyle(e).outlineStyle,value:e.value}))
    await slider.press('ArrowRight')
    report.after=await slider.evaluate(e=>({active:document.activeElement===e,focusVisible:e.matches(':focus-visible'),outlineStyle:getComputedStyle(e).outlineStyle,outlineWidth:getComputedStyle(e).outlineWidth,value:e.value}))
    if(!report.after.active || !report.after.focusVisible || report.after.outlineStyle==='none' || Number(report.after.value)!==.55)throw new Error('Keyboard focus/change did not work')
    await section.getByRole('button',{name:'复位本例',exact:true}).click()
    await page.keyboard.press('Tab')
    const copy=section.getByRole('button',{name:'复制当前记录',exact:true})
    report.tab=await copy.evaluate(e=>({active:document.activeElement===e,focusVisible:e.matches(':focus-visible'),outlineStyle:getComputedStyle(e).outlineStyle}))
    if(!report.tab.active || !report.tab.focusVisible || report.tab.outlineStyle==='none')throw new Error('Tab button focus not visible')
    report.passed=true
  }catch(error){report.error=String(error.stack)}
  return report
}
