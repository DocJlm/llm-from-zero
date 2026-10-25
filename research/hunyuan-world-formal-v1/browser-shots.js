async page => {
 const base='http://127.0.0.1:4215/llm-from-zero/zh-cn/',shots=[];
 for(const [kind,width,dark] of [['hidden',1280,false],['hidden',390,true],['world',1280,false],['world',390,true]]){
  await page.goto(base+'labs/doorway-world');await page.locator('.reading-toolbar').waitFor();await page.setViewportSize({width,height:4000});
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
  const root=page.locator(kind==='hidden'?'[data-hidden-branch]':'[data-persistent-world]');await root.locator('select').first().waitFor();
  if(kind==='hidden')await root.locator('[data-control="hidden-camera"]').selectOption(width===390?'C1':'C0');
  else {await root.locator('[data-control="world-variant"]').selectOption(width===390?'M_dual1':'wrong_absent');await root.locator('[data-control="world-camera"]').selectOption('C1');await root.locator('details summary').click()}
  await root.locator('img').first().waitFor();await page.waitForFunction(selector=>[...document.querySelectorAll(selector+' img')].every(im=>im.complete&&im.naturalWidth===96&&!im.classList.contains('pending')),kind==='hidden'?'[data-hidden-branch]':'[data-persistent-world]');
  const style=await page.addStyleTag({content:'html,*{scroll-behavior:auto!important}.VPNav,.VPLocalNav,.reading-progress{visibility:hidden!important}'});
  await root.evaluate(e=>window.scrollTo(0,Math.max(0,e.getBoundingClientRect().top+scrollY-20)));await page.waitForTimeout(100);
  const file=`output/playwright/hunyuan-world-formal/clean-${kind}-${width}.png`;await root.screenshot({path:file,animations:'disabled'});shots.push({file,kind,width,dark,fixed_navigation_hidden_for_element_capture_only:true});await style.evaluate(e=>e.remove());
 }
 return {passed:true,screenshots:shots};
}
