async page => {
 const shots=[],checks=[];const c=page.locator('[data-window-fifo]'),l=page.locator('[data-shared-prefix]');
 const settle=async()=>{await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));};
 await c.getByRole('button',{name:'恢复窗口4',exact:true}).click();await l.locator('[data-control="mode"]').selectOption('flat');
 for(const width of [1365,390,320]){
  await page.setViewportSize({width,height:width===1365?1800:844});await page.emulateMedia({colorScheme:width===320?'dark':'light'});await settle();
  for(const [name,root]of [['fifo',c],['prefix',l]]){
   const targets=width===1365?[root]:[root,root.locator('.branch-metrics').first(),root.getByRole('button',{name:name==='fifo'?'恢复窗口4':'恢复前缀例1',exact:true})];
   for(let i=0;i<targets.length;i++){const y=await targets[i].evaluate(el=>{const y=Math.max(0,Math.min(document.documentElement.scrollHeight-innerHeight,scrollY+el.getBoundingClientRect().top-110));scrollTo({top:y,behavior:'instant'});return y});await page.waitForFunction(y=>Math.abs(scrollY-y)<2,y);await settle();await page.mouse.move(1,1);const path=`output/playwright/minimax-m2-formal/v1/${name}-${width}-final-${i}.png`;await page.screenshot({path});shots.push(path);}
  }
  const pre=page.locator('.vp-doc div.language-powershell').first().locator('pre');const y=await pre.evaluate(el=>{const y=Math.max(0,Math.min(document.documentElement.scrollHeight-innerHeight,scrollY+el.getBoundingClientRect().top-110));scrollTo({top:y,behavior:'instant'});return y});await page.waitForFunction(y=>Math.abs(scrollY-y)<2,y);await settle();
  // Earlier screenshots could catch native arrow-key scroll animation and layout transitions.
  await pre.evaluate(el=>el.scrollLeft=0);await page.waitForFunction(()=>document.querySelector('.vp-doc div.language-powershell pre').scrollLeft===0);
  let path=`output/playwright/minimax-m2-formal/v1/code-${width}-final-left.png`;await page.screenshot({path});shots.push(path);
  const geometry=await pre.evaluate(el=>({client:el.clientWidth,scroll:el.scrollWidth,overflow:getComputedStyle(el).overflowX}));
  if(geometry.scroll>geometry.client){await pre.evaluate(el=>el.scrollLeft=el.scrollWidth);await page.waitForFunction(()=>{const e=document.querySelector('.vp-doc div.language-powershell pre');return Math.abs(e.scrollLeft-(e.scrollWidth-e.clientWidth))<1;});path=`output/playwright/minimax-m2-formal/v1/code-${width}-final-right.png`;await page.screenshot({path});shots.push(path);}
  if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow');checks.push({width,...geometry});
 }
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await settle();const report={passed:true,checks,screenshots:shots};page.__mmAudit.visualFinal=report;return report;
}
