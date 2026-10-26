async page=>{
 const rows=[],screenshots=[],base='http://127.0.0.1:4221/llm-from-zero/zh-cn/';
 for(const [slug,selector,key]of [['models/seed-code','[data-seed-code-filter]','filter'],['papers/seed-coder','[data-seed-code-fim]','fim'],['papers/seed-diffusion','[data-seed-code-diffusion]','diffusion']]){
  await page.goto(base+slug);await page.locator(selector).waitFor();await page.setViewportSize({width:390,height:900});
  for(const dark of [false,true]){await page.evaluate(d=>document.documentElement.classList.toggle('dark',d),dark);const metrics=await page.locator(selector).evaluate(e=>({document:document.documentElement.scrollWidth,width:e.getBoundingClientRect().width,scroll:e.scrollWidth}));if(metrics.document>391||metrics.scroll>metrics.width+1)throw Error(JSON.stringify(metrics));const path=`output/playwright/seed-code-formal-v1/initial-${key}-${dark?'dark':'light'}.png`;await page.locator(selector).screenshot({path});screenshots.push(path);rows.push({slug,dark,metrics})}
 }
 return {passed:true,scope:'initial build visual check only; known FIM runtime issue still open',rows,screenshots};
}
