async page => {
  await page.setViewportSize({width:390,height:1100});
  await page.waitForFunction(()=>{const s=document.querySelector('.VPSidebar');return !s||s.getBoundingClientRect().right<=1});
  const root=page.locator('[data-video-generation-mode="joint"]');await root.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-120,behavior:'instant'}));
  await page.screenshot({path:'output/playwright/video-generation1616-formal/mobile390-joint-settled.png'});
  await page.setViewportSize({width:320,height:1100});
  const answer=page.locator('.vp-doc details:not(.raw)').last();if(await answer.getAttribute('open')===null)await answer.locator('summary').click();
  return {passed:true,shot:'output/playwright/video-generation1616-formal/mobile390-joint-settled.png',math:await answer.locator('.katex-display').evaluateAll(es=>es.map(e=>({text:e.textContent.slice(-150),tag:e.tagName,class:e.className,width:e.clientWidth,scroll:e.scrollWidth,tabindex:e.getAttribute('tabindex'),overflow:getComputedStyle(e).overflowX,parent:{tag:e.parentElement.tagName,class:e.parentElement.className,width:e.parentElement.clientWidth,scroll:e.parentElement.scrollWidth,tabindex:e.parentElement.getAttribute('tabindex'),overflow:getComputedStyle(e.parentElement).overflowX}}))),diagnostics:page.videoFormalQA};
}
