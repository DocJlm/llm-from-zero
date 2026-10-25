async page => {
 const files=[];await page.setViewportSize({width:390,height:1000});
 for(const slug of ['models/seed-thinking','papers/seed-thinking','labs/warehouse-route']){
  await page.goto('http://127.0.0.1:4217/llm-from-zero/zh-cn/'+slug);await page.locator('.reading-toolbar').waitFor();
  await page.evaluate(()=>{document.documentElement.classList.remove('dark');window.scrollTo(0,0)});
  const file='output/playwright/seed-formal/intro-'+slug.replace('/','-')+'-390-light.png';await page.screenshot({path:file,animations:'disabled'});files.push(file);
 }
 return {passed:true,screenshots:files};
}
