async page => {
 await page.emulateMedia({reducedMotion:'reduce'});const screenshots=[],checks=[];
 async function shot(name,root,target=root){
  await target.evaluate(el=>scrollTo({top:el.getBoundingClientRect().top+scrollY-110,behavior:'instant'}));await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  const before=await target.boundingBox(),geometry=await root.evaluate(el=>({left:el.getBoundingClientRect().left,scroll:el.scrollWidth,client:el.clientWidth,page:document.documentElement.scrollWidth,viewport:innerWidth}));
  if(geometry.page>geometry.viewport+1||geometry.scroll>geometry.client+1||geometry.left<0)throw new Error('overflow '+name);
  const path=`output/playwright/minimax-music3-formal/${name}.png`;await page.screenshot({path});const after=await target.boundingBox();if(Math.abs(after.y-before.y)>2||after.y<70||after.y>160)throw new Error('framing '+name);screenshots.push(path);checks.push({name,...geometry,target_y:after.y});
 }
 for(const width of [1365,390,320]){
  await page.setViewportSize({width,height:1000});const h=page.locator('[data-music-hierarchy]'),w=page.locator('[data-music-window]');
  await h.getByRole('button',{name:'恢复层次算例'}).click();await w.getByRole('button',{name:'恢复分窗算例'}).click();
  await shot(`hierarchy-${width}-top`,h);await shot(`window-${width}-top`,w);
  if(width<1000){await shot(`hierarchy-${width}-middle`,h,h.locator('.music-frames>li').nth(2));await shot(`window-${width}-middle`,w,w.locator('.music-window-detail'))}
  if(width!==390){await h.locator('[data-control="leak"]').check();await shot(`hierarchy-${width}-leak`,h,h.locator('.music-frames>li').nth(1));await h.locator('[data-control="leak"]').uncheck();await w.locator('[data-control="crop"]').uncheck();await shot(`window-${width}-uncropped`,w,w.locator('.music-window-detail'));await w.locator('[data-control="crop"]').check()}
 }
 await page.emulateMedia({colorScheme:'dark'});await page.reload();await page.waitForLoadState('networkidle');await page.locator('[data-music-window]').waitFor();if(!(await page.locator('html').getAttribute('class'))?.includes('dark'))throw new Error('dark');
 for(const [name,selector,middle]of [['hierarchy','[data-music-hierarchy]','.music-frames>li:nth-child(3)'],['window','[data-music-window]','.music-window-detail']]){const root=page.locator(selector);await shot(`${name}-dark-320-top`,root);await shot(`${name}-dark-320-middle`,root,root.locator(middle))}
 await page.emulateMedia({colorScheme:'light'});await page.reload();await page.waitForLoadState('networkidle');await page.setViewportSize({width:1365,height:1000});const report={passed:true,checks,screenshots};page.__musicAudit.responsive=report;return report;
}
