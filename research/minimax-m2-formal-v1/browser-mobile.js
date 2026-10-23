async page => {
 const screenshots=[],checks=[],f=page.locator('[data-window-fifo]'),p=page.locator('[data-shared-prefix]');
 await f.getByRole('button',{name:'全窗按完成顺序',exact:true}).click();await p.locator('[data-control="mode"]').selectOption('dedup');
 for(const width of [390,320]){
  await page.setViewportSize({width,height:844});await page.emulateMedia({colorScheme:width===320?'dark':'light'});
  for(const [name,root]of [['fifo',f],['prefix',p]]){
   await root.scrollIntoViewIfNeeded();const shot=`output/playwright/minimax-m2-formal/v1/${name}-${width}.png`;await root.screenshot({path:shot});screenshots.push(shot);
   const boxes=await root.locator('button,input,select,strong[data-value]').evaluateAll(es=>es.map(e=>({tag:e.tagName,value:e.textContent,left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right,client:e.clientWidth,scroll:e.scrollWidth})));
   if(boxes.some(b=>b.left<0||b.right>width+1||b.scroll>b.client+1&&b.tag!=='INPUT'))throw new Error('clipped control '+JSON.stringify({width,name,boxes}));
   if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow');checks.push({width,name,boxes});
  }
  const table=p.getByRole('region',{name:'五项损失权重表，可横向滚动'});await table.evaluate(e=>e.scrollLeft=0);await table.focus();await table.press('ArrowRight');await page.waitForFunction(()=>document.querySelector('.prefix-ledger').scrollLeft>0);const scroll=await table.evaluate(e=>({scrollLeft:e.scrollLeft,client:e.clientWidth,scroll:e.scrollWidth}));if(scroll.scrollLeft<=0)throw new Error('table keyboard did not scroll');checks.push({width,table_keyboard_scroll:scroll});
 }
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});const report={passed:true,checks,screenshots};page.__mmAudit.mobile=report;return report;
}
