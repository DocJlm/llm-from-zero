async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},screenshots=[];
 for(const [slug,selector,name,width,dark] of [
  ['labs/revision-ledger','.vp-doc div[class*="language-"]','commands',390,false],
  ['labs/revision-ledger','.katex-display','cache-formula',1365,true],
  ['papers/mistral-general','.katex-display','router-formula',390,false],
  ['papers/mistral-general','.check-question','exercise',390,true],
 ]){
  await page.goto('http://127.0.0.1:4234/llm-from-zero/zh-cn/'+slug);await page.locator('.reading-toolbar').waitFor();await page.waitForLoadState('networkidle');await page.waitForTimeout(1100);
  await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
  const el=page.locator(selector).first();if(name==='exercise')await el.locator('summary').click();
  await el.evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-130,behavior:'instant'}));await page.waitForTimeout(300);
  const box=await el.boundingBox();assert(box&&box.y>=80&&box.y<300,'target visible '+name);
  const path=`output/playwright/mistral-general-formal-v1/production-v2/details/${name}-${width}-${dark?'dark':'light'}.png`;await page.screenshot({path,animations:'disabled'});screenshots.push({path,target:box});
 }
 return {passed:true,visible_target_screenshots:4,screenshots,audit:page.__mistralGeneralAudit};
}
