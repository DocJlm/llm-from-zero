async page => {
 const shots=[],checks=[];const c=page.locator('[data-cispo-weights]'),l=page.locator('[data-response-length]');
 const settle=async()=>{await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));};
 await c.getByRole('button',{name:'遗漏停止梯度',exact:true}).click();await l.getByRole('checkbox').check();
 for(const width of [1365,390,320]){
  await page.setViewportSize({width,height:width===1365?1800:844});await page.emulateMedia({colorScheme:width===320?'dark':'light'});await settle();
  for(const [name,root]of [['cispo',c],['length',l]]){
   const targets=width===1365?[root]:[root,root.locator('.branch-metrics').first(),root.getByRole('button',{name:name==='cispo'?'恢复2%到5%':'恢复2词与8词',exact:true})];
   for(let i=0;i<targets.length;i++){await targets[i].evaluate(el=>scrollTo(0,scrollY+el.getBoundingClientRect().top-110));await settle();await page.mouse.move(1,1);const path=`output/playwright/minimax-m1-formal/v1/${name}-${width}-final-${i}.png`;await page.screenshot({path});shots.push(path);}
  }
  const pre=page.locator('.vp-doc div.language-powershell').first().locator('pre');await pre.evaluate(el=>scrollTo(0,scrollY+el.getBoundingClientRect().top-110));await settle();
  // Earlier screenshots could catch native arrow-key scroll animation and layout transitions.
  await pre.evaluate(el=>el.scrollLeft=0);await page.waitForFunction(()=>document.querySelector('.vp-doc div.language-powershell pre').scrollLeft===0);
  let path=`output/playwright/minimax-m1-formal/v1/code-${width}-final-left.png`;await page.screenshot({path});shots.push(path);
  const geometry=await pre.evaluate(el=>({client:el.clientWidth,scroll:el.scrollWidth,overflow:getComputedStyle(el).overflowX}));
  if(geometry.scroll>geometry.client){await pre.evaluate(el=>el.scrollLeft=el.scrollWidth);await page.waitForFunction(()=>{const e=document.querySelector('.vp-doc div.language-powershell pre');return Math.abs(e.scrollLeft-(e.scrollWidth-e.clientWidth))<1;});path=`output/playwright/minimax-m1-formal/v1/code-${width}-final-right.png`;await page.screenshot({path});shots.push(path);}
  if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow');checks.push({width,...geometry});
 }
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await settle();const report={passed:true,checks,screenshots:shots};page.__mmAudit.visualFinal=report;return report;
}
