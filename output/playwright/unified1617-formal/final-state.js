async page => {
  await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'让同一张小图接受四种任务',exact:true}).click()
  await page.waitForURL('**/labs/unified-multimodal')
  await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}))
  await page.waitForFunction(()=>scrollY===0&&!document.querySelector('.reading-progress'),{},{timeout:10000})
  const path='output/playwright/unified1617-formal/lab-desktop-top-stable.png'
  await page.screenshot({path})
  return {passed:Object.values(page.unifiedFormalQA).every(a=>!a.length),shots:[path],url:page.url(),diagnostics:page.unifiedFormalQA,scope:'formal production preview only; no public deployment'}
}
