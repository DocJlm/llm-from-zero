async page => {
 const screenshots=[],checks=[];const table=page.getByRole('region',{name:'五项损失权重表，可横向滚动'});
 for(const width of [390,320]){
  await page.setViewportSize({width,height:844});await page.emulateMedia({colorScheme:width===320?'dark':'light'});
  const y=await table.evaluate(el=>{const y=scrollY+el.getBoundingClientRect().top-120;scrollTo({top:y,behavior:'instant'});return y});await page.waitForFunction(y=>Math.abs(scrollY-y)<2,y);
  for(const side of ['left','right']){
   await table.evaluate((e,side)=>e.scrollLeft=side==='left'?0:e.scrollWidth,side);await page.waitForFunction(side=>{const e=document.querySelector('.prefix-ledger');return side==='left'?e.scrollLeft===0:Math.abs(e.scrollLeft-(e.scrollWidth-e.clientWidth))<1},side);
   const shot=`output/playwright/minimax-m2-formal/v1/table-${width}-${side}.png`;await page.screenshot({path:shot});screenshots.push(shot);
  }
  const math=page.locator('.katex-display').first();await math.evaluate(el=>scrollTo({top:scrollY+el.getBoundingClientRect().top-120,behavior:'instant'}));const geometry=await math.evaluate(el=>({width:el.clientWidth,scroll:el.scrollWidth,overflow:getComputedStyle(el).overflowX}));if(geometry.scroll>geometry.width&&!['auto','scroll'].includes(geometry.overflow))throw new Error('formula clips');const shot=`output/playwright/minimax-m2-formal/v1/lab-formula-${width}.png`;await page.screenshot({path:shot});screenshots.push(shot);checks.push({width,formula:geometry});
 }
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});const report={passed:true,checks,screenshots};page.__mmAudit.tableFormula=report;return report;
}
