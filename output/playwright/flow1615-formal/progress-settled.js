async page => {
  const before=await page.evaluate(()=>({y:scrollY,label:document.querySelector('.reading-progress')?.getAttribute('aria-label')}));
  if(!before.y)throw Error('Expected a scrolled reading position');
  await page.locator('.reading-progress').press('Enter');
  await page.waitForFunction(()=>scrollY===0&&!document.querySelector('.reading-progress'));
  const after=await page.evaluate(()=>({y:scrollY,progressControlPresent:!!document.querySelector('.reading-progress')}));
  await page.screenshot({path:'output/playwright/flow1615-formal/mobile-page-top-settled.png'});
  return {passed:Object.values(page.formalFlowQA).every(a=>a.length===0),checks:[{returnToTopAndFadeComplete:true,before,after}],
    shots:['output/playwright/flow1615-formal/mobile-page-top-settled.png'],diagnostics:page.formalFlowQA,
    scope:'targeted wait for return-to-top control removal; previous screenshot caught its fade; no product change'};
}
