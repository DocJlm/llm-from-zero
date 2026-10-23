async page => {
 const screenshots=[],states=[];await page.goto('http://127.0.0.1:4203/llm-from-zero/zh-cn/labs/av-layout');await page.locator('[data-av-reference]').waitFor();await page.emulateMedia({reducedMotion:'reduce'});
 async function shot(name,loc){await loc.evaluate(el=>scrollTo({top:el.getBoundingClientRect().top+scrollY-110,behavior:'instant'}));await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));const path=`output/playwright/minimax-h3-formal/${name}.png`;await page.screenshot({path});screenshots.push(path);states.push({name,pageWidth:await page.evaluate(()=>document.documentElement.scrollWidth),viewport:await page.evaluate(()=>innerWidth)});}
 for(const width of [390,320]){
  await page.setViewportSize({width,height:1000});await shot('reference-middle-'+width,page.locator('[data-av-reference] .av-strips li').nth(5));await shot('clock-middle-'+width,page.locator('[data-av-clock] .av-budget'));
 }
 await page.emulateMedia({colorScheme:'dark'});await page.reload();await page.locator('[data-av-reference]').waitFor();await shot('reference-middle-dark-320',page.locator('[data-av-reference] .av-strips li').nth(5));await shot('clock-middle-dark-320',page.locator('[data-av-clock] .av-budget'));
 await page.emulateMedia({colorScheme:'light'});await page.reload();await page.setViewportSize({width:390,height:1000});
 const material=page.locator('.vp-doc img[alt="原创运动输入的八个时间切片"]');await material.waitFor();if(!await material.evaluate(el=>el.complete&&el.naturalWidth>0))throw new Error('material image');await shot('original-material-390',material);
 await shot('full-design-390',page.getByRole('heading',{name:/4. B：微型模型、损失与完整训练/}));
 if(states.some(x=>x.pageWidth>x.viewport+1))throw new Error('overflow');await page.setViewportSize({width:1365,height:1000});const report={passed:true,states,screenshots,material_loaded:true};page.__h3Audit.visual=report;return report;
}
