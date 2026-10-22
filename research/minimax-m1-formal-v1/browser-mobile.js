async page => {
 const screenshots=[],checks=[];const c=page.locator('[data-cispo-weights]'),l=page.locator('[data-response-length]');
 await c.getByRole('button',{name:'遗漏停止梯度',exact:true}).click();await l.getByRole('checkbox').check();
 for(const width of [390,320]){
  await page.setViewportSize({width,height:844});await page.emulateMedia({colorScheme:width===320?'dark':'light'});
  for(const [name,root]of [['cispo',c],['length',l]]){
   await root.scrollIntoViewIfNeeded();const path=`output/playwright/minimax-m1-formal/v1/${name}-${width}.png`;await root.screenshot({path});screenshots.push(path);
   const boxes=await root.locator('button,input,select,strong[data-value]').evaluateAll(es=>es.map(e=>({tag:e.tagName,value:e.textContent,left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right,client:e.clientWidth,scroll:e.scrollWidth})));
   if(boxes.some(b=>b.left<0||b.right>width+1||b.scroll>b.client+1&&b.tag!=='INPUT'))throw new Error('clipped control '+JSON.stringify({width,name,boxes}));
   if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow');checks.push({width,name,boxes});
  }
 }
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});
 const report={passed:true,checks,screenshots};page.__mmAudit.mobile=report;return report;
}
