async (page) => {
  const checks=[],screens=[]
  const box=page.locator('[data-tinystories-mode="parameters"]')
  const expected=[3745984,8278400,19702528,51987968,68514048,66155520,78748672]
  await page.setViewportSize({width:1365,height:1000})
  await page.evaluate(()=>document.fonts.ready)
  for(let i=0;i<expected.length;i++){
    await box.getByRole('combobox',{name:'发布配置',exact:true}).selectOption(String(i))
    await page.waitForFunction(v=>Number(document.querySelector('[data-value="parameters"]').textContent.replaceAll(',',''))===v,expected[i])
    checks.push({configuration:i,total:expected[i]})
  }
  await box.getByRole('button',{name:'复位本例'}).click()
  async function shot(name){
    await box.evaluate(el=>window.scrollTo(0,el.getBoundingClientRect().top+scrollY-95))
    await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
    const target='output/playwright/tinystories-formal/'+name+'.png'
    await page.screenshot({path:target});screens.push(target)
    const size=await page.evaluate(()=>({client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}))
    if(size.scroll>size.client+1)throw new Error('page overflow '+JSON.stringify(size))
  }
  await shot('model-desktop-published')
  await box.getByRole('combobox',{name:'词表与位置条件',exact:true}).selectOption('teaching')
  await page.waitForFunction(()=>document.querySelector('[data-value="parameters"]').textContent==='1,071,232')
  await box.locator('summary').click()
  if(!(await box.getByText('当前只改V和T，没有取得论文中的token选择映射或原训练运行。').isVisible()))throw new Error('teaching caveat missing')
  await shot('model-desktop-teaching')
  await box.locator('summary').click()
  await box.getByRole('button',{name:'复位本例'}).click()
  const answers=page.getByText('展开完整解答',{exact:true})
  if(await answers.count()!==6)throw new Error('model exercise count')
  for(let i=0;i<6;i++){await answers.nth(i).click();if(!await answers.nth(i).evaluate(el=>el.parentElement.open))throw new Error('answer did not open')}
  for(let i=0;i<6;i++)await answers.nth(i).click()
  await page.setViewportSize({width:390,height:844});await shot('model-390-light')
  await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
  await page.setViewportSize({width:320,height:780});await shot('model-320-dark')
  const colors=await box.evaluate(el=>({text:getComputedStyle(el).color,background:getComputedStyle(el).backgroundColor,accent:getComputedStyle(el).getPropertyValue('--ts-accent')}))
  await page.emulateMedia({colorScheme:'light'});await page.setViewportSize({width:1365,height:1000})
  return {passed:true,published_checks:checks,teaching_total:1071232,source_details_opened:true,exercise_answers_opened:6,screenshots:screens,dark_colors:colors,math_nodes:await page.locator('.vp-doc .katex').count()}
}
