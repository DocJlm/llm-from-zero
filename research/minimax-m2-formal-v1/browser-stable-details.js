async page => {
 const screenshots=[],checks=[];
 const settle=()=>page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));
 for(const width of [390,320]){
  await page.setViewportSize({width,height:844});await page.emulateMedia({colorScheme:width===320?'dark':'light'});await settle();
  if(width===390){const table=page.getByRole('region',{name:'五项损失权重表，可横向滚动'});await table.evaluate(e=>{e.scrollLeft=0;scrollTo({top:scrollY+e.getBoundingClientRect().top-120,behavior:'instant'})});await settle();const shot='output/playwright/minimax-m2-formal/v1/table-390-left-stable.png';await page.screenshot({path:shot});screenshots.push(shot);}
  const math=page.locator('.katex-display').first();await math.evaluate(e=>{e.scrollLeft=e.scrollWidth;scrollTo({top:scrollY+e.getBoundingClientRect().top-120,behavior:'instant'})});await page.waitForFunction(()=>{const e=document.querySelector('.katex-display');return Math.abs(e.scrollLeft-(e.scrollWidth-e.clientWidth))<1});await settle();const shot=`output/playwright/minimax-m2-formal/v1/lab-formula-${width}-right.png`;await page.screenshot({path:shot});screenshots.push(shot);checks.push({width,formula_right:await math.evaluate(e=>({left:e.scrollLeft,client:e.clientWidth,scroll:e.scrollWidth}))});
 }
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await settle();return {passed:true,checks,screenshots};
}
