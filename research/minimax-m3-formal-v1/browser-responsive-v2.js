async page => {
 await page.emulateMedia({reducedMotion:"reduce"});
 const screenshots=[],checks=[],sb=page.locator('[data-sparse-blocks]'),pm=page.locator('[data-probability-merge]');
 async function shot(name,root){await root.evaluate(el=>scrollTo({top:el.getBoundingClientRect().top+scrollY-100,behavior:"instant"}));await page.mouse.move(1,1);await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));const geometry=await root.evaluate(el=>({x:el.getBoundingClientRect().left,width:el.getBoundingClientRect().width,scroll:el.scrollWidth,client:el.clientWidth,page:document.documentElement.scrollWidth,viewport:innerWidth}));if(geometry.page>geometry.viewport+1||geometry.scroll>geometry.client+1||geometry.x<0)throw new Error('overflow '+name+JSON.stringify(geometry));const path=`output/playwright/minimax-m3-formal/v2-${name}.png`;await root.screenshot({path});screenshots.push(path);checks.push({name,...geometry});}
 for(const width of [1365,390,320]){
  await page.setViewportSize({width,height:1000});await sb.getByRole('button',{name:'恢复选块算例'}).click();await shot('blocks-'+width,sb);
  await sb.locator('[data-control="future"]').check();await shot('blocks-future-'+width,sb);await sb.getByRole('button',{name:'恢复选块算例'}).click();
  await pm.getByRole('button',{name:'恢复概率算例'}).click();await shot('probability-mean-'+width,pm);
  await pm.getByRole('button',{name:'先截取还是先平均',exact:true}).click();await shot('probability-support-'+width,pm);
  await pm.getByRole('button',{name:'分块输出怎么合并',exact:true}).click();await shot('probability-combine-'+width,pm);
 }
 await page.emulateMedia({colorScheme:'dark'});await page.reload();await page.locator('[data-sparse-blocks]').waitFor();const dark=await page.locator('html').getAttribute('class');if(!dark?.includes('dark'))throw new Error('dark not applied');await shot('blocks-dark-320',sb);await pm.getByRole('button',{name:'先截取还是先平均',exact:true}).click();await shot('probability-dark-320',pm);
 await page.emulateMedia({colorScheme:'light'});await page.reload();await page.setViewportSize({width:1365,height:1000});
 const report={passed:true,checks,screenshots,dark};page.__msaAudit.responsive=report;return report;
}
