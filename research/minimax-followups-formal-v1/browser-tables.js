async page => {
 const kind=page.url().includes('/models/')?'model':'lab',screenshots=[],checks=[];
 const table=page.locator('.vp-doc table').filter({hasText:kind==='model'?'固定来源位置':'开发集完整世界成功'}).first(),math=page.locator('.vp-doc .katex-display').last();
 for(const width of [390,320]){
  await page.setViewportSize({width,height:900});await table.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-120));await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));
  const geometry=await table.evaluate(el=>({client:el.clientWidth,scroll:el.scrollWidth,overflow:getComputedStyle(el).overflowX}));if(geometry.scroll>geometry.client&&!['auto','scroll'].includes(geometry.overflow))throw new Error('table clip');
  await table.evaluate(el=>el.scrollLeft=0);await table.hover();let moved=0;if(geometry.scroll>geometry.client){await page.mouse.wheel(300,0);await page.waitForFunction(label=>Array.from(document.querySelectorAll('.vp-doc table')).find(el=>el.textContent.includes(label))?.scrollLeft>0,kind==='model'?'固定来源位置':'开发集完整世界成功');moved=await table.evaluate(el=>el.scrollLeft)}
  for(const side of ['left','right']){await table.evaluate((el,side)=>el.scrollLeft=side==='left'?0:el.scrollWidth,side);const path=`output/playwright/minimax-followups-formal/v2/${kind}-table-${width}-${side}.png`;await page.screenshot({path});screenshots.push(path)}
  await math.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-120));const formula=await math.evaluate(el=>({client:el.clientWidth,scroll:el.scrollWidth,overflow:getComputedStyle(el).overflowX,tabindex:el.getAttribute('tabindex')}));if(formula.scroll>formula.client&&!['auto','scroll'].includes(formula.overflow))throw new Error('formula clip');let keyboard=0;
  if(formula.scroll>formula.client){await math.evaluate(el=>el.scrollLeft=0);await math.focus();await math.press('ArrowRight');await page.waitForFunction(()=>document.activeElement?.scrollLeft>0);keyboard=await math.evaluate(el=>el.scrollLeft);await math.evaluate(el=>el.scrollLeft=el.scrollWidth)}
  const path=`output/playwright/minimax-followups-formal/v2/${kind}-formula-${width}.png`;await page.screenshot({path});screenshots.push(path);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow');checks.push({width,table:geometry,horizontal_wheel_moved:moved,formula,keyboard_moved:keyboard})
 }
 await page.setViewportSize({width:1365,height:1000});const report={passed:true,kind,checks,screenshots};(page.__mmAudit.tableFormula??=[]).push(report);return report;
}
