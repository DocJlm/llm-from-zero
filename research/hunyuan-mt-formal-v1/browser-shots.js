async page => {
 const screenshots=[];
 await page.goto('http://127.0.0.1:4216/llm-from-zero/zh-cn/labs/reservation-translation');
 for(const width of [390,1365])for(const kind of ['contract','kl','packed']){
  await page.setViewportSize({width,height:4000});await page.evaluate(dark=>document.documentElement.classList.toggle('dark',dark),width===390);
  const root=page.locator('[data-translation-'+kind+']');await root.waitFor();
  const style=await page.addStyleTag({content:'html,*{scroll-behavior:auto!important}.VPNav,.VPLocalNav,.reading-progress{visibility:hidden!important}'});
  await root.evaluate(e=>window.scrollTo(0,Math.max(0,e.getBoundingClientRect().top+scrollY-20)));
  const file=`output/playwright/hunyuan-mt-formal/clean-${kind}-${width}.png`;await root.screenshot({path:file,animations:'disabled'});
  screenshots.push({file,kind,width,dark:width===390,fixed_navigation_hidden_for_element_capture_only:true});await style.evaluate(e=>e.remove());
 }
 return {passed:true,screenshots,scope:'Additional isolated component inspection; normal-page layout captures retained unchanged'};
}
