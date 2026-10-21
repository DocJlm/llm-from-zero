async page => {
  const title='带读原始GLM：怎样一边看上下文，一边把空补回来'
  if(!await page.getByRole('heading',{name:'收藏的文章',exact:true}).isVisible())throw new Error('favorites section')
  if(!await page.getByRole('button',{name:'移除收藏：'+title,exact:true}).isVisible())throw new Error('favorite missing')
  await page.screenshot({path:'output/playwright/glm-formal/reading-library.png'})
  await page.getByRole('link',{name:title,exact:true}).first().click();await page.waitForURL('**/zh-cn/papers/glm')
  await page.getByRole('navigation',{name:'相关讲解与实验'}).getByRole('link',{name:'用CPU检查GLM的补空位置与间接偷看',exact:true}).click()
  await page.waitForURL('**/zh-cn/labs/glm-blank-infilling')
  await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'})
  await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
  await page.locator('.vp-doc pre').first().evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-105))
  await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'))
  await page.screenshot({path:'output/playwright/glm-formal/lab-320-dark-command.png'})
  if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('code page overflow')
  return {passed:true,library_favorite_visible:true,library_resume_to_paper:true,paper_related_to_lab:true,screenshots:['output/playwright/glm-formal/reading-library.png','output/playwright/glm-formal/lab-320-dark-command.png']}
}
