async page => {
 const screenshots=[];
 for(const [slug,selector,label] of [['labs/shop-count','.vp-doc div.language-powershell','commands'],['models/mistral-small-models','.vp-doc table','parameter-table'],['models/mistral-early','.vp-doc table','versions'],['papers/ministral3','.katex-display','SwiGLU-formula']]){
  await page.goto('http://127.0.0.1:4232/llm-from-zero/zh-cn/'+slug);await page.locator(selector).first().waitFor();
  const target=['parameter-table','versions'].includes(label)?page.locator(selector).last():page.locator(selector).first();
  for(const [width,dark] of [[390,false],[1365,true]]){
   await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);await target.scrollIntoViewIfNeeded();await page.waitForTimeout(200);
   if(await page.evaluate(()=>document.documentElement.classList.contains('dark'))!==dark)throw Error('unexpected theme');
   const file=`output/playwright/ministral3-formal-v1/details/${label}-${width}-${dark?'dark':'light'}.png`;await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
  }
 }
 return {passed:true,screenshots,audit:page.__ministral3Audit};
}
