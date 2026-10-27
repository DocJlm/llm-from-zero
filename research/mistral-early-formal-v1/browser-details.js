async page => {
 const screenshots=[];
 for(const [slug,selector,label] of [['papers/mistral-7b','[data-mistral-window] .mi-scroll','cache-table'],['papers/mixtral','[data-mistral-router] .mi-scroll','expert-table']]){
  await page.goto('http://127.0.0.1:4231/llm-from-zero/zh-cn/'+slug);await page.locator(selector).first().waitFor();
  for(const [width,dark] of [[390,false],[1365,true]]){
   await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);await page.locator(selector).first().scrollIntoViewIfNeeded();await page.waitForTimeout(200);
   const file=`output/playwright/mistral-early-formal-v1/details/${label}-${width}-${dark?'dark':'light'}.png`;await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
  }
 }
 return {passed:true,screenshots,audit:page.__mistralAudit};
}
