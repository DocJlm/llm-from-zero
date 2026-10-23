async page => {
 await page.emulateMedia({reducedMotion:'reduce'});const screenshots=[],checks=[];
 async function shot(name,root,bottom=false){
  const target=bottom?root.getByRole('button').last():root;
  await target.evaluate(el=>scrollTo({top:el.getBoundingClientRect().top+scrollY-110,behavior:'instant'}));await page.mouse.move(1,1);await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  const geometry=await root.evaluate(el=>({x:el.getBoundingClientRect().left,width:el.getBoundingClientRect().width,scroll:el.scrollWidth,client:el.clientWidth,page:document.documentElement.scrollWidth,viewport:innerWidth}));
  if(geometry.page>geometry.viewport+1||geometry.scroll>geometry.client+1||geometry.x<0)throw new Error(name+JSON.stringify(geometry));
  const path=`output/playwright/minimax-h3-formal/${name}.png`;await page.screenshot({path});screenshots.push(path);checks.push({name,...geometry});
 }
 for(const width of [1365,390,320]){
  await page.setViewportSize({width,height:1000});
  for(const [name,selector]of [['reference','[data-av-reference]'],['clock','[data-av-clock]']]){
   const root=page.locator(selector);await shot(`${name}-${width}-top`,root);if(width<1000)await shot(`${name}-${width}-bottom`,root,true);
  }
 }
 await page.emulateMedia({colorScheme:'dark'});await page.reload();await page.locator('[data-av-clock]').waitFor();
 if(!(await page.locator('html').getAttribute('class'))?.includes('dark'))throw new Error('dark');
 for(const [name,selector]of [['reference','[data-av-reference]'],['clock','[data-av-clock]']]){await shot(`${name}-dark-320-top`,page.locator(selector));await shot(`${name}-dark-320-bottom`,page.locator(selector),true)}
 await page.emulateMedia({colorScheme:'light'});await page.reload();await page.setViewportSize({width:1365,height:1000});
 const report={passed:true,checks,screenshots};page.__h3Audit.responsive=report;return report;
}
