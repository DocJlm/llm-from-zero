async page => {
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();const slider=page.getByRole('slider',{name:/^字号/});await slider.focus();await slider.press('End');await page.getByRole('button',{name:'阅读设置',exact:true}).click()
 const results=[],screenshots=[]
 for(const width of [320,390]){
  await page.setViewportSize({width,height:844});await page.locator('.vp-doc .katex-display').last().evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-220))
  const value=await page.evaluate(()=>({width:innerWidth,font:getComputedStyle(document.querySelector('.vp-doc p')).fontSize,client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}))
  if(value.font!=='22px'||value.scroll>value.client+1)throw Error('Lab font/overflow')
  results.push(value);const path='output/playwright/maxproof-formal/lab-font22-'+width+'.png';await page.screenshot({path,timeout:15000,animations:'disabled'});screenshots.push(path)
 }
 await page.setViewportSize({width:1365,height:1000});await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.getByRole('button',{name:'阅读设置',exact:true}).click()
 return {passed:true,results,screenshots}
}
