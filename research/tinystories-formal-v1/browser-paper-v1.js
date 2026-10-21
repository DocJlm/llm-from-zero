async (page) => {
  const norm=page.locator('[data-tinystories-mode="normalization"]'),over=page.locator('[data-tinystories-mode="overlap"]')
  const checks=[],screens=[]
  async function value(box,key,expected){
    const actual=await box.locator(`[data-value="${key}"]`).textContent()
    if(actual!==expected)throw new Error(`${key}: ${actual} != ${expected}`)
    checks.push({key,expected})
  }
  async function settle(){await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'))}
  async function shot(box,name){await box.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-105));await settle();const file='output/playwright/tinystories-formal/'+name+'.png';await page.screenshot({path:file});screens.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('horizontal overflow')}
  await page.setViewportSize({width:1365,height:1000});await page.evaluate(()=>document.fonts.ready)
  await value(norm,'normalized-old','0.8000');await value(norm,'normalized-new','0.5714')
  await shot(norm,'paper-normalization-desktop')
  for(const [text,expected] of [['8','0.8000'],['3','未定义'],['2','未定义'],['','未定义'],['6','1.3333']]){
    await norm.getByRole('spinbutton',{name:'新比较集合的最大值',exact:true}).fill(text)
    await value(norm,'normalized-new',expected)
  }
  await norm.getByRole('button',{name:'复位本例'}).click()
  await norm.getByRole('spinbutton',{name:'原分s',exact:true}).fill('')
  await value(norm,'normalized-old','未定义');await norm.getByRole('button',{name:'复位本例'}).click()
  await value(over,'membership','2 / 3');await value(over,'clipped','1 / 3')
  await shot(over,'paper-overlap-desktop')
  await over.getByRole('textbox',{name:'参照文本',exact:true}).fill('red boat red boat')
  await value(over,'membership','3 / 3');await value(over,'clipped','3 / 3')
  await over.getByRole('textbox',{name:'候选文本',exact:true}).fill('one')
  await value(over,'membership','未定义');await value(over,'clipped','未定义')
  await over.getByRole('button',{name:'复位本例'}).click()
  await over.getByRole('textbox',{name:'参照文本',exact:true}).fill('')
  await value(over,'clipped','0 / 3');await over.getByRole('button',{name:'复位本例'}).click()
  for(const [n,a,b] of [['1','4 / 4','2 / 4'],['3','0 / 2','0 / 2'],['4','0 / 1','0 / 1']]){
    await over.getByRole('combobox',{name:'相邻词数n',exact:true}).selectOption(n)
    await value(over,'membership',a);await value(over,'clipped',b)
  }
  await over.getByRole('button',{name:'复位本例'}).click()
  const answers=page.getByText('展开完整解答',{exact:true});if(await answers.count()!==6)throw new Error('paper exercise count')
  for(let i=0;i<6;i++){await answers.nth(i).click();if(!await answers.nth(i).evaluate(el=>el.parentElement.open))throw new Error('exercise not open')}
  for(let i=0;i<6;i++)await answers.nth(i).click()
  await page.setViewportSize({width:390,height:844});await settle();await shot(over,'paper-overlap-390-light')
  await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
  await page.setViewportSize({width:320,height:780});await settle();await shot(norm,'paper-normalization-320-dark')
  await over.getByRole('textbox',{name:'候选文本',exact:true}).fill('one');await shot(over,'paper-empty-320-dark')
  await over.getByRole('button',{name:'复位本例'}).click();await page.emulateMedia({colorScheme:'light'});await page.setViewportSize({width:1365,height:1000});await settle()
  return {passed:true,checks,exercise_answers_opened:6,screenshots:screens,math_nodes:await page.locator('.vp-doc .katex').count()}
}
