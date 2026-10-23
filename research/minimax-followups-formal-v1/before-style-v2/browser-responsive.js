async page => {
 const screenshots=[],checks=[],d=page.locator('[data-denominator]'),s=page.locator('[data-selection-bias]');
 async function shot(name,loc){await loc.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-90));await page.mouse.move(1,1);await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const geometry=await page.evaluate(()=>({scroll:document.documentElement.scrollWidth,client:document.documentElement.clientWidth}));if(geometry.scroll>geometry.client+1)throw new Error('overflow '+name);const path='output/playwright/minimax-followups-formal/v1/'+name+'.png';await page.screenshot({path});screenshots.push(path);checks.push({name,...geometry})}
 for(const width of [320,390,1365]){
  await page.setViewportSize({width,height:width<500?900:1000});await d.getByRole('button',{name:'恢复历史例子',exact:true}).click();await s.getByRole('button',{name:'恢复10个候选',exact:true}).click();
  await shot('time-'+width,d.locator('h3'));await shot('selection-'+width,s.locator('h3'));await shot('distribution-'+width,s.locator('figure'));
 }
 await page.setViewportSize({width:320,height:900});await d.locator('[data-control="old"]').fill('0.1');await d.locator('[data-control="current"]').fill('60');await shot('time-extreme-320',d.locator('.branch-metrics'));
 await s.getByRole('button',{name:'100个候选',exact:true}).click();await shot('selection100-320',s.locator('figure'));
 const details=s.locator('details');if(await details.getAttribute('open')===null)await details.locator('summary').click();await shot('probability-table-320',details);
 await page.emulateMedia({colorScheme:'dark'});await shot('selection-dark-320',s.locator('h3'));await page.emulateMedia({colorScheme:'light'});
 await d.getByRole('button',{name:'恢复历史例子',exact:true}).click();await s.getByRole('button',{name:'恢复10个候选',exact:true}).click();await page.setViewportSize({width:1365,height:1000});
 const report={passed:true,checks,screenshots};page.__mmAudit.responsive=report;return report;
}
