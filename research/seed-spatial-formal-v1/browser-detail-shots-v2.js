async page => {
 const screenshots=[];await page.goto('http://127.0.0.1:4230/llm-from-zero/zh-cn/papers/depth-anything-3');await page.locator('[data-spatial-camera]').waitFor();await page.locator('[data-spatial-evaluation]').waitFor();
 for(const [name,selector,width,dark] of [['camera-figures-mobile','[data-spatial-camera] .ss-figures',390,false],['camera-results-mobile','[data-spatial-camera] .ss-cards',390,true],['evaluation-figure-mobile','[data-spatial-evaluation] figure',390,false],['evaluation-results-mobile','[data-spatial-evaluation] .ss-cards',390,true],['auc-results-mobile','[data-spatial-evaluation] .ss-divider .ss-cards',390,false],['camera-figures-desktop','[data-spatial-camera] .ss-figures',1365,false],['camera-results-desktop','[data-spatial-camera] .ss-cards',1365,true],['evaluation-figure-desktop','[data-spatial-evaluation] figure',1365,false]]){
  await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
  await page.locator(selector).first().evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-100,behavior:'instant'}));await page.waitForTimeout(200);
  const file='output/playwright/seed-spatial-formal-v1/details-v2/'+name+'.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
 }
 return {passed:true,screenshots,audit:page.__seedSpatialAudit};
}
