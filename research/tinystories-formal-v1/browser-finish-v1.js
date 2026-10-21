async page => {
  const paperTitle='TinyStories原文带读：一段像故事的话，究竟证明了什么'
  if(!await page.getByRole('heading',{name:'收藏的文章',exact:true}).isVisible())throw new Error('favorites section')
  if(!await page.getByRole('button',{name:'移除收藏：'+paperTitle,exact:true}).isVisible())throw new Error('favorite missing from library')
  await page.screenshot({path:'output/playwright/tinystories-formal/reading-library.png'})
  await page.getByRole('link',{name:'TinyStories模型专题：先认清拿到的是哪一个小模型',exact:true}).click()
  await page.waitForURL('**/zh-cn/models/tinystories')
  const model=page.locator('[data-tinystories-mode="parameters"]')
  await model.waitFor();await page.setViewportSize({width:390,height:844})
  const screenshots=['output/playwright/tinystories-formal/reading-library.png']
  async function shot(locator,name){await locator.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const file='output/playwright/tinystories-formal/'+name+'.png';await page.screenshot({path:file});screenshots.push(file);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('overflow')}
  await shot(model,'model-390-light-settled')
  await shot(model.locator('.ts-ledger'),'model-390-ledger-bottom')
  await page.getByRole('navigation',{name:'相关讲解与实验'}).getByRole('link',{name:paperTitle,exact:true}).click()
  await page.waitForURL('**/zh-cn/papers/tinystories')
  const overlap=page.locator('[data-tinystories-mode="overlap"]');await overlap.waitFor()
  await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'})
  await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
  await overlap.getByRole('textbox',{name:'候选文本',exact:true}).fill('one')
  await shot(overlap.locator('.ts-results'),'paper-320-empty-result')
  await overlap.getByRole('button',{name:'复位本例'}).click()
  return {passed:true,library_favorite_visible:true,library_resume_to_model:true,model_related_to_paper:true,settled_viewports_checked:[390,320],screenshots}
}
