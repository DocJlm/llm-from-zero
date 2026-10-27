async page => {
 const screenshots=[];
 await page.goto('http://127.0.0.1:4231/llm-from-zero/zh-cn/papers/mistral-7b');await page.locator('.mi-timeline').waitFor();
 for(const [width,dark] of [[320,false],[1365,true]]){
  await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);await page.locator('.mi-timeline').scrollIntoViewIfNeeded();
  const file=`output/playwright/mistral-early-formal-v1/details/timeline-${width}-${dark?'dark':'light'}.png`;await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
 }
 await page.goto('http://127.0.0.1:4231/llm-from-zero/zh-cn/papers/mixtral');await page.locator('[data-router-repeat] summary').click();await page.setViewportSize({width:390,height:900});
 await page.locator('[data-router-repeat]').scrollIntoViewIfNeeded();const file='output/playwright/mistral-early-formal-v1/details/repetition-390-dark.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
 return {passed:true,screenshots,audit:page.__mistralAudit};
}
