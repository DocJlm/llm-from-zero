async page => {
 const base='http://127.0.0.1:4218/llm-from-zero/zh-cn/',screenshots=[];
 for(const [slug,widgets] of [['models/seed-oss',[['shape','[data-oss-shape]']]],['labs/two-counter',[['budget','[data-oss-budget]'],['recovery','[data-oss-recovery]']]]]){
  await page.goto(base+slug);await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__);await page.waitForTimeout(300);
  for(const width of [390,1365])for(const dark of [false,true]){await page.setViewportSize({width,height:1000});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
   for(const [name,selector] of widgets){const file=`output/playwright/seed-oss-formal/clean-${name}-${width}-${dark?'dark':'light'}.png`;await page.locator(selector).screenshot({path:file,animations:'disabled',style:'.VPNav { visibility: hidden !important; }'});screenshots.push(file)}
  }
 }
 return {passed:true,screenshots,capture_note:'Temporarily hide only the fixed global VPNav during element crops to avoid screenshot stitching overlap; original viewport and element screenshots retained.',audit:page.__ossAudit};
}
